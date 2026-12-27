import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from html import escape
from typing import List, Optional, Tuple
from zoneinfo import ZoneInfo

from src.api.client import CoCClient
from src.config import Config
from src.history import save_event
from src.logic.analyzer import WarAnalyzer
from src.redaction import safe_error
from src.report.sheets import GoogleSheetsReporter


@dataclass
class ClanRunResult:
    clan_tag: str
    clan_name: str
    status: str
    report_label: Optional[str] = None
    sheet_name: Optional[str] = None
    reason: Optional[str] = None

    def display_name(self) -> str:
        if self.report_label:
            return f"{self.clan_name} ({self.report_label})"
        if self.reason:
            return f"{self.clan_name} ({self.reason})"
        return self.clan_name


@dataclass
class PipelineResult:
    triggered_by: str
    started_at: str
    finished_at: str = ""
    clans: List[ClanRunResult] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)

    @property
    def generated(self) -> List[ClanRunResult]:
        return [clan for clan in self.clans if clan.status == "generated"]

    @property
    def skipped(self) -> List[ClanRunResult]:
        return [clan for clan in self.clans if clan.status == "skipped"]

    @property
    def failed(self) -> List[ClanRunResult]:
        return [clan for clan in self.clans if clan.status == "error"]

    @property
    def ok(self) -> bool:
        return not self.errors and not self.failed

    def to_dict(self) -> dict:
        return {
            "triggered_by": self.triggered_by,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "ok": self.ok,
            "generated": [clan.display_name() for clan in self.generated],
            "skipped": [clan.display_name() for clan in self.skipped],
            "failed": [clan.display_name() for clan in self.failed],
            "errors": self.errors,
        }

    def summary_text(self) -> str:
        generated = ", ".join(clan.display_name() for clan in self.generated) or "None"
        skipped = ", ".join(clan.display_name() for clan in self.skipped) or "None"
        failed = ", ".join(clan.display_name() for clan in self.failed) or "None"
        status = "Success" if self.ok else "Finished with errors"
        return (
            f"CWL Pipeline {status}\n"
            f"Triggered by: {self.triggered_by}\n"
            f"Started: {self.started_at}\n"
            f"Finished: {self.finished_at}\n"
            f"Generated: {generated}\n"
            f"Skipped: {skipped}\n"
            f"Failed: {failed}"
        )

    def summary_html(self) -> str:
        generated = ", ".join(clan.display_name() for clan in self.generated) or "None"
        skipped = ", ".join(clan.display_name() for clan in self.skipped) or "None"
        failed = ", ".join(clan.display_name() for clan in self.failed) or "None"
        status = "Success" if self.ok else "Finished with errors"
        return (
            f"<b>CWL Pipeline {status}</b>\n\n"
            f"Triggered by: {escape(self.triggered_by)}\n"
            f"Started: {escape(self.started_at)}\n"
            f"Finished: {escape(self.finished_at)}\n"
            f"Generated: {escape(generated)}\n"
            f"Skipped: {escape(skipped)}\n"
            f"Failed: {escape(failed)}"
        )


def run_pipeline(triggered_by: str = "cli", client: Optional[CoCClient] = None, reporter: Optional[GoogleSheetsReporter] = None) -> PipelineResult:
    result = PipelineResult(triggered_by=triggered_by, started_at=now_local_string())
    client = client or CoCClient()
    reporter = reporter or GoogleSheetsReporter()

    print("[INFO] Starting ClashWarAnalytics Sheets pipeline...")

    for clan_tag in Config.CLAN_TAGS:
        clan_tag = clan_tag.strip()
        print("\n---------------------------------------------------")
        print(f"[INFO] Processing Clan Tag: {clan_tag}")
        print("---------------------------------------------------")

        try:
            clan_result = process_clan(client, reporter, clan_tag)
            result.clans.append(clan_result)
        except Exception as exc:
            reason = safe_error(exc)
            message = f"{clan_tag}: {reason}"
            print(f"[ERROR] {message}")
            result.errors.append(message)
            result.clans.append(ClanRunResult(clan_tag=clan_tag, clan_name=clan_tag, status="error", reason=reason))

    result.finished_at = now_local_string()
    print("[DONE] Pipeline finished.")
    return result


def process_clan(client: CoCClient, reporter: GoogleSheetsReporter, clan_tag: str) -> ClanRunResult:
    clan_info = client.get_clan_info(clan_tag)
    if not clan_info:
        return ClanRunResult(clan_tag=clan_tag, clan_name=clan_tag, status="error", reason="could not fetch clan info")

    clan_name = clan_info.get("name", "Clan")
    member_list = clan_info.get("memberList", [])
    print(f"[INFO] Clan '{clan_name}' roster loaded: {len(member_list)} members.")

    league_group = client.get_league_group(clan_tag)
    if not league_group or "rounds" not in league_group:
        print(f"[WARN] {clan_name} ({clan_tag}) is not in an active CWL group. Skipping.")
        return ClanRunResult(clan_tag=clan_tag, clan_name=clan_name, status="skipped", reason="No CWL")

    analyzer = WarAnalyzer(member_list)
    processed_wars, incomplete_wars, missing_rounds = process_league_rounds(client, analyzer, league_group, clan_tag)

    complete = bool(processed_wars) and not incomplete_wars and not missing_rounds
    # A missing earlier round would change the event date and round numbers.
    started = []
    for war in processed_wars:
        if war.get("state") not in ("warEnded", "inWar"):
            break
        started.append(war)
    if complete or (started and (not missing_rounds or min(missing_rounds) > len(started))):
        report_label = build_report_label(league_group, started)
        if Config.HISTORY_DB:
            try:
                save_event(
                    Config.HISTORY_DB, clan_tag, clan_name, member_list,
                    league_group.get("season"), report_label, started,
                )
            except Exception as exc:
                # The local archive must never prevent the existing Sheets export.
                print(f"[WARN] CWL history could not be saved ({type(exc).__name__}).")
    if complete:
        print(f"[INFO] CWL completed for {clan_name}. Updating Sheets tab ({report_label})...")
        sorted_stats = analyzer.get_sorted_stats(sort_by="net_balance")
        sheet_name = reporter.generate(sorted_stats, clan_name, report_label)
        return ClanRunResult(
            clan_tag=clan_tag,
            clan_name=clan_name,
            status="generated",
            report_label=report_label,
            sheet_name=sheet_name,
        )

    reason = build_skip_reason(processed_wars, incomplete_wars, missing_rounds)
    print(f"[STOP] Report skipped for {clan_name} ({reason}).")
    return ClanRunResult(clan_tag=clan_tag, clan_name=clan_name, status="skipped", reason=reason)


def process_league_rounds(client: CoCClient, analyzer: WarAnalyzer, league_group: dict, clan_tag: str) -> Tuple[list, list, list]:
    rounds = league_group.get("rounds", [])
    processed_wars = []
    seen_tags = set()
    incomplete_wars = []
    missing_rounds = []

    print(f"[INFO] Found {len(rounds)} rounds to process.")

    for index, round_data in enumerate(rounds, start=1):
        war_tags = round_data.get("warTags", [])
        found_our_war = False

        for war_tag in war_tags:
            if war_tag == "#0" or war_tag in seen_tags:
                continue

            war_data = client.get_league_war(war_tag)
            if not war_data:
                continue

            clan_tag_in_war = war_data.get("clan", {}).get("tag")
            opponent_tag_in_war = war_data.get("opponent", {}).get("tag")

            if clan_tag_in_war == clan_tag or opponent_tag_in_war == clan_tag:
                state = war_data.get("state")
                print(f"   > Round {index}: {state}")
                analyzer.process_round(war_data, clan_tag)
                seen_tags.add(war_tag)
                processed_wars.append(dict(war_data, warTag=war_tag))

                if state != "warEnded":
                    incomplete_wars.append(f"R{index}: {state or 'unknown'}")

                found_our_war = True
                break

        if not found_our_war:
            print(f"   > Round {index}: No data or Prep Day.")
            missing_rounds.append(index)

        time.sleep(0.5)

    return processed_wars, incomplete_wars, missing_rounds


def build_report_label(league_group: dict, wars: list) -> str:
    timestamps = []
    for war in wars:
        for field_name in ("preparationStartTime", "startTime", "endTime"):
            parsed = parse_coc_time(war.get(field_name))
            if parsed is not None:
                timestamps.append(parsed)
                break

    if timestamps:
        return min(timestamps).strftime("%Y-%m-%d")

    season = league_group.get("season")
    if season:
        return str(season)

    return now_local().strftime("%Y-%m-%d")


def build_skip_reason(processed_wars: list, incomplete_wars: list, missing_rounds: list) -> str:
    reasons = []
    if missing_rounds:
        reasons.append(f"missing rounds: {', '.join(map(str, missing_rounds))}")
    if incomplete_wars:
        reasons.append(f"unfinished wars: {', '.join(incomplete_wars)}")
    if not processed_wars:
        reasons.append("no wars found")
    return "; ".join(reasons)


def parse_coc_time(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None

    for fmt in ("%Y%m%dT%H%M%S.%fZ", "%Y%m%dT%H%M%SZ"):
        try:
            parsed = datetime.strptime(value, fmt).replace(tzinfo=timezone.utc)
            return parsed.astimezone(ZoneInfo(Config.REPORT_TIMEZONE))
        except ValueError:
            continue
    return None


def now_local() -> datetime:
    return datetime.now(ZoneInfo(Config.REPORT_TIMEZONE))


def now_local_string() -> str:
    return now_local().strftime("%Y-%m-%d %H:%M:%S")
