import os
import re
import pandas as pd
from typing import Optional


class ExcelReporter:
    @staticmethod
    def _safe_fragment(value: str, fallback: str) -> str:
        safe = "".join([c for c in str(value or "") if c.isalnum() or c in (' ', '_', '-')]).strip()
        return re.sub(r"\s+", " ", safe) or fallback

    @staticmethod
    def _build_sheet_name(clan_name: str, report_label: Optional[str]) -> str:
        safe_clan = ExcelReporter._safe_fragment(clan_name, "Clan")
        safe_label = ExcelReporter._safe_fragment(
            report_label or pd.Timestamp.now().strftime("%Y-%m-%d"),
            pd.Timestamp.now().strftime("%Y-%m-%d")
        )

        # Excel sheet names are limited to 31 chars. Keep the event label intact
        # because it is what prevents two CWL reports in the same month colliding.
        separator = " "
        max_clan_len = max(1, 31 - len(separator) - len(safe_label))
        sheet_name = f"{safe_clan[:max_clan_len].rstrip()}{separator}{safe_label}"
        return sheet_name[:31]

    @staticmethod
    def generate(data: list, clan_name: str, filename: str = "CWL_History.xlsx", report_label: Optional[str] = None):
        df = pd.DataFrame([vars(d) for d in data])

        # Filter out inactive players
        if 'attacks_used' in df.columns and 'defense_count' in df.columns:
            df = df[(df['attacks_used'] > 0) | (df['defense_count'] > 0)]

        if df.empty:
            print(f"[WARN] No active data for clan: {clan_name}.")
            return

        if 'stars_earned' in df.columns and 'stars_conceded' in df.columns:
            df['net_balance'] = df['stars_earned'] - df['stars_conceded']

        columns_map = {
            'name': 'Jugador',
            'town_hall_level': 'TH',
            'attacks_used': 'Ataques',
            'three_star_count': '3 Estrellas',
            'two_star_count': '2 Estrellas',
            'one_star_count': '1 Estrella',
            'zero_star_count': '0 Estrellas',
            'stars_earned': 'Estrellas Atq.',
            'avg_destruction': 'Destr %',
            'avg_stars_attack': 'Prom. Atq',
            'defense_count': 'Defensas',
            'stars_conceded': 'Estrellas Def.',
            'avg_stars_defense': 'Prom. Def',
            'avg_destruction_defense': '% Dest. Recib.',
            'net_balance': 'Balance Neto'
        }

        cols_to_use = [c for c in columns_map.keys() if c in df.columns]
        df = df[cols_to_use].rename(columns=columns_map)

        target_order = [
            'Jugador',
            'TH',
            'Ataques',
            '3 Estrellas',
            '2 Estrellas',
            '1 Estrella',
            '0 Estrellas',
            'Estrellas Atq.',
            'Destr %',
            'Prom. Atq',
            'Defensas',
            'Estrellas Def.',
            'Prom. Def',
            '% Dest. Recib.',
            'Balance Neto'
        ]

        df = df[[col for col in target_order if col in df.columns]]

        cols_percent = ['Destr %', '% Dest. Recib.']
        for col in cols_percent:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce') / 100.0

        sheet_name = ExcelReporter._build_sheet_name(clan_name, report_label)

        all_sheets = {}
        if os.path.exists(filename):
            try:
                all_sheets = pd.read_excel(filename, sheet_name=None)
            except Exception as e:
                print(f"[INFO] Could not read existing file (creating new): {e}")

        all_sheets[sheet_name] = df

        with pd.ExcelWriter(filename, engine='xlsxwriter') as writer:
            workbook = writer.book

            fmt_header = workbook.add_format({
                'bold': True,
                'font_color': '#FFFFFF',
                'bg_color': '#356854',
                'align': 'center',
                'valign': 'vcenter'
            })
            fmt_percent_odd = workbook.add_format({'num_format': '0.00%', 'align': 'center', 'valign': 'vcenter', 'bg_color': '#f6f8f9'})
            fmt_percent_even = workbook.add_format({'num_format': '0.00%', 'align': 'center', 'valign': 'vcenter', 'bg_color': '#ffffff'})
            fmt_decimal_odd = workbook.add_format({'num_format': '0.00', 'align': 'center', 'valign': 'vcenter', 'bg_color': '#f6f8f9'})
            fmt_decimal_even = workbook.add_format({'num_format': '0.00', 'align': 'center', 'valign': 'vcenter', 'bg_color': '#ffffff'})
            fmt_center_odd = workbook.add_format({'align': 'center', 'valign': 'vcenter', 'bg_color': '#f6f8f9'})
            fmt_center_even = workbook.add_format({'align': 'center', 'valign': 'vcenter', 'bg_color': '#ffffff'})
            fmt_left_odd = workbook.add_format({'align': 'left', 'valign': 'vcenter', 'bg_color': '#f6f8f9'})
            fmt_left_even = workbook.add_format({'align': 'left', 'valign': 'vcenter', 'bg_color': '#ffffff'})

            used_table_names = set()
            for name, sheet_df in all_sheets.items():
                sheet_df.to_excel(writer, sheet_name=name, index=False, startrow=1, header=False)

                ws = writer.sheets[name]
                rows_count, cols_count = sheet_df.shape
                if cols_count == 0:
                    continue

                table_last_row = rows_count
                table_last_col = cols_count - 1

                column_settings = [{'header': col_name} for col_name in sheet_df.columns]
                clean_name = re.sub(r'[^A-Za-z0-9]', '', name) or 'Report'
                table_name = f"Tbl_{clean_name}"[:240]
                table_suffix = 1
                original_table_name = table_name
                while table_name in used_table_names:
                    table_suffix += 1
                    table_name = f"{original_table_name}_{table_suffix}"[:255]
                used_table_names.add(table_name)

                ws.add_table(0, 0, table_last_row, table_last_col, {
                    'name': table_name,
                    'columns': column_settings,
                    'style': 'Table Style Light 1',
                    'autofilter': False,
                    'banded_rows': False
                })

                ws.autofilter(0, 0, table_last_row, table_last_col)

                for col_idx in range(cols_count):
                    ws.write(0, col_idx, sheet_df.columns[col_idx], fmt_header)

                for i, col in enumerate(sheet_df.columns):
                    max_len = max(
                        len(str(col)),
                        sheet_df[col].astype(str).map(len).max() if not sheet_df[col].empty else 0
                    )
                    ws.set_column(i, i, max_len + 4)

                for row_idx in range(1, rows_count + 1):
                    is_odd = (row_idx - 1) % 2 == 0
                    for col_idx, col in enumerate(sheet_df.columns):
                        cell_value = sheet_df.iloc[row_idx - 1, col_idx]
                        if col in ['Destr %', '% Dest. Recib.']:
                            cell_fmt = fmt_percent_odd if is_odd else fmt_percent_even
                        elif col in ['Prom. Atq', 'Prom. Def']:
                            cell_fmt = fmt_decimal_odd if is_odd else fmt_decimal_even
                        elif col == 'Jugador':
                            cell_fmt = fmt_left_odd if is_odd else fmt_left_even
                        else:
                            cell_fmt = fmt_center_odd if is_odd else fmt_center_even
                        ws.write(row_idx, col_idx, cell_value, cell_fmt)

                if 'Balance Neto' in sheet_df.columns:
                    net_idx = sheet_df.columns.get_loc('Balance Neto')
                    ws.conditional_format(1, net_idx, table_last_row, net_idx, {
                        'type': '3_color_scale',
                        'min_color': '#F8696B',
                        'mid_color': '#FFFFFF',
                        'max_color': '#63BE7B'
                    })

        print(f"[EXCEL] Report generated successfully: {filename} ({sheet_name})")

