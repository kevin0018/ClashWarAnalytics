<script setup lang="ts">
import { computed, nextTick, onUnmounted, ref, useId, watch } from 'vue'
import Icon from './Icon.vue'

interface Choice {
  value: string
  label: string
  detail?: string
}

const props = defineProps<{
  label: string
  options: Choice[]
  modelValue: string
  disabled: boolean
  calendar?: boolean
}>()
const emit = defineEmits<{ 'update:modelValue': [value: string] }>()

// Customizable selects retain native focus, type-ahead and top-layer positioning.
const native = CSS.supports('appearance: base-select') && CSS.supports('selector(::picker(select))')
const id = useId()
const root = ref<HTMLElement>()
const trigger = ref<HTMLElement>()
const menu = ref<HTMLElement>()
const selected = computed(() => props.options.findIndex(item => item.value === props.modelValue))
const caption = computed(() => props.options[selected.value]?.label ?? props.label)
const active = ref(-1)
const expanded = computed(() => active.value >= 0)

function select(value: string) {
  close()
  if (!props.disabled && value !== props.modelValue) emit('update:modelValue', value)
}

// Disabling a focused form control while a report loads can send focus to the body.
let restoreFocus = false
watch(() => props.disabled, async disabled => {
  if (disabled) {
    restoreFocus = !!root.value?.contains(document.activeElement)
    close()
  } else if (restoreFocus) {
    await nextTick()
    if (document.activeElement === document.body) {
      (native ? menu : trigger).value?.focus({ preventScroll: true })
    }
    restoreFocus = false
  }
})

// Listbox fallback for engines without a styleable select popup.
function close() {
  active.value = -1
  document.removeEventListener('pointerdown', outside)
}
function outside(event: PointerEvent) {
  if (!root.value?.contains(event.target as Node)) close()
}
onUnmounted(close)

function highlight(index: number) {
  active.value = Math.max(0, Math.min(props.options.length - 1, index))
  nextTick(() => menu.value?.children[active.value]?.scrollIntoView({ block: 'nearest' }))
}
function open() {
  if (props.disabled || !props.options.length) return
  document.addEventListener('pointerdown', outside)
  highlight(selected.value)
}
function toggle() {
  if (native) return
  trigger.value?.focus({ preventScroll: true })
  if (expanded.value) close()
  else open()
}
function navigate(event: KeyboardEvent) {
  if (event.altKey || event.ctrlKey || event.metaKey) return
  switch (event.key) {
    case 'Escape':
      if (!expanded.value) return
      close()
      break
    case 'Enter':
    case ' ':
      if (expanded.value) select(props.options[active.value].value)
      else open()
      break
    case 'ArrowDown':
    case 'ArrowUp':
      if (expanded.value) highlight(active.value + (event.key === 'ArrowDown' ? 1 : -1))
      else open()
      break
    case 'Home':
    case 'End':
      if (!expanded.value) open()
      highlight(event.key === 'Home' ? 0 : props.options.length - 1)
      break
    default: return
  }
  event.preventDefault()
}
</script>

<template>
  <div ref="root" class="context-picker" :class="{ expanded, calendar }">
    <component :is="native ? 'span' : 'button'" ref="trigger" class="caption"
      v-bind="native ? { 'aria-hidden': true } : {
        type: 'button', role: 'combobox', value: modelValue, disabled, 'aria-label': label,
        'aria-expanded': expanded, 'aria-controls': id,
        'aria-activedescendant': expanded ? id + '-' + active : undefined,
      }"
      @click="toggle" @keydown="navigate" @blur="close">
      <Icon v-if="calendar" name="calendar" />
      <span class="value">{{ caption }}</span>
      <Icon class="chevron" name="down" />
    </component>
    <component :is="native ? 'select' : 'div'" ref="menu" :aria-label="label"
      v-bind="native ? { value: modelValue, disabled } : { id, role: 'listbox', hidden: !expanded }"
      @change="select(($event.target as HTMLSelectElement).value)">
      <component :is="native ? 'option' : 'div'" v-for="(item, index) in options" :key="item.value"
        class="choice" :class="{ highlighted: active === index }"
        v-bind="native ? { value: item.value } : {
          id: id + '-' + index, role: 'option', 'aria-selected': item.value === modelValue,
          onMousedown: (event: MouseEvent) => event.preventDefault(), onClick: () => select(item.value),
        }">
        <span>{{ item.label }}</span>
        <small v-if="item.detail">{{ ' ' + item.detail }}</small>
        <Icon class="check" name="check" />
      </component>
    </component>
  </div>
</template>

<style scoped>
.context-picker {
  position: relative; min-width: 0; max-width: 100%; color: var(--ink);
  -webkit-tap-highlight-color: transparent;
  --list-width: min(310px, 100vw - 96px);
  --list-height: min(355px, 55dvh);
  --list-shadow: 0 10px 28px #06151826, 0 2px 6px #06151816;
}
.calendar { flex-shrink: 0; --list-width: min(234px, 100vw - 96px) }
.caption {
  display: flex; align-items: center; gap: 9px; text-align: left; min-height: 38px;
  max-width: 100%; font: 700 33px/1.15 var(--display); letter-spacing: -.055em;
}
.value {
  min-width: 0; overflow-wrap: anywhere; overflow: hidden;
  display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical;
}
.chevron { width: 21px; height: 21px; color: var(--quiet) }
.calendar .caption {
  min-height: 35px; padding: 0 10px; gap: 7px; color: var(--text); background: var(--soft);
  font: 560 13px/1.35 'Inter Variable', sans-serif; letter-spacing: -.012em; border-radius: 7px;
}
.calendar .caption svg { width: 16px; height: 16px }
.calendar .caption svg:first-child { color: var(--accent) }
.context-picker:hover .chevron, .expanded .chevron { color: var(--accent) }
.expanded .chevron { transform: rotate(180deg) }
.expanded .caption { color: var(--accent) }
.context-picker:has(> select:focus-visible) .caption, .caption:focus-visible {
  outline: 2px solid var(--focus); outline-offset: 3px; border-radius: 6px;
}
select, select:disabled {
  appearance: base-select; position: absolute; inset: 0; width: 100%; height: 100%;
  border: none; padding: 0; opacity: 0; font-size: 16px;
}
.context-picker:has(select:open) .chevron { transform: rotate(180deg); color: var(--accent) }
.context-picker:has(select:open) .caption { color: var(--accent) }
/* Keep the fallback selector independent of unsupported picker pseudo-elements. */
select::picker(select) {
  appearance: base-select; margin-block: 6px;
  width: var(--list-width); max-height: var(--list-height); padding: 5px;
  border: 1px solid var(--line); border-radius: 10px; box-shadow: var(--list-shadow);
  background: var(--surface); color: var(--text); overflow: auto; overscroll-behavior: contain;
}
[role=listbox] {
  position: absolute; top: calc(100% + 6px); left: 0; z-index: 3;
  width: var(--list-width); max-height: var(--list-height); padding: 5px;
  border: 1px solid var(--line); border-radius: 10px; box-shadow: var(--list-shadow);
  background: var(--surface); color: var(--text); overflow: auto; overscroll-behavior: contain;
}
.choice {
  display: flex; align-items: center; min-height: 44px; padding: 9px 10px; gap: 10px;
  color: var(--text); background: transparent; border-radius: 6px; cursor: pointer; white-space: normal;
  font: 550 14px/1.35 'Inter Variable', sans-serif; letter-spacing: -.012em;
}
.choice::checkmark { display: none }
.choice span { flex: 1; min-width: 0; overflow-wrap: anywhere }
.choice small { color: var(--quiet); font: 500 12px var(--numbers); overflow-wrap: anywhere; max-width: 39% }
.choice .check { visibility: hidden }
.choice:is(:checked, [aria-selected=true]) {
  color: var(--accent); background: var(--result); font-weight: 680;
}
.choice:is(:checked, [aria-selected=true]) .check { visibility: visible }
.choice:hover { background: var(--hover) }
.choice:is(:focus-visible, .highlighted) { outline: 2px solid var(--focus); outline-offset: -2px }
@media (max-width: 970px) {
  .caption { font-size: 29px }
}
@media (max-width: 369px) {
  .caption { font-size: 25px }
  .choice:has(small) { display: grid; grid-template-columns: 1fr auto; row-gap: 3px }
  .choice small { grid-column: 1; max-width: none }
  .choice:has(small) .check { grid-area: 1 / 2 / 3 }
}
@media (pointer: coarse) {
  .context-picker .caption { min-height: 44px }
}
</style>
