<template>
  <PageFrame title="Maintenance" subtitle="Every repair ticket, from first report to finished work.">
    <template #actions>
      <Button size="sm" @click="load"><template #prefix><Icon name="refresh" :size="13" /></template>Refresh</Button>
      <Button variant="solid" size="sm" :disabled="board && !board.can.create" @click="flagOpen = true">
        <template #prefix><Icon name="plus" :size="13" /></template>Report damage
      </Button>
    </template>

    <div v-if="!board" class="p-10 text-center text-sm text-ink-gray-5">{{ failure || 'Loading…' }}</div>

    <template v-else>
      <!-- Mobile Segmented Column Tabs -->
      <div class="flex rounded-lg border border-outline-gray-2 bg-surface-gray-2 p-1 lg:hidden">
        <button
          v-for="state in board.states"
          :key="state"
          class="flex flex-1 items-center justify-center gap-1.5 rounded-md py-1.5 text-xs-semibold transition-all"
          :class="activeMobileState === state ? 'bg-surface-base text-ink-gray-9' : 'text-ink-gray-6'"
          @click="activeMobileState = state"
        >
          <span class="h-1.5 w-1.5 rounded-full" :class="DOT[state]" />
          <span>{{ state === 'Attention Required' ? 'Attention' : state }}</span>
          <span class="rounded-full bg-surface-gray-2 px-1 text-[10px] tabular font-medium text-ink-gray-7">
            {{ board.columns[state].length }}
          </span>
        </button>
      </div>

      <!-- Kanban Columns: Tab-filtered on Mobile, 3-column Grid on Desktop -->
      <div class="grid min-h-0 flex-1 gap-4 lg:grid-cols-3">
        <section
          v-for="state in board.states"
          :key="state"
          class="flex min-h-[260px] flex-col rounded-lg border border-outline-gray-2 bg-surface-gray-2/60"
          :class="activeMobileState === state ? 'flex' : 'hidden lg:flex'"
        >
          <header class="flex items-center gap-2 px-3.5 py-2.5">
            <span class="h-2 w-2 rounded-full" :class="DOT[state]" />
            <span class="text-sm-semibold text-ink-gray-9">{{ state }}</span>
            <span class="rounded-full bg-surface-base px-2 text-xs tabular text-ink-gray-6 ring-1 ring-outline-gray-2">{{ board.columns[state].length }}</span>
          </header>
          <ul class="flex flex-1 flex-col gap-2 overflow-y-auto px-2.5 pb-2.5">
            <li v-for="ticket in board.columns[state]" :key="ticket.name">
              <button
                class="w-full rounded-lg border border-outline-gray-2 bg-surface-base p-3 text-left hover:border-outline-gray-4 active:bg-surface-gray-1 transition-colors"
                @click="openTicket(ticket.name)"
              >
                <div class="flex items-start justify-between gap-2">
                  <div class="min-w-0">
                    <div class="truncate text-sm-semibold text-ink-gray-9">{{ ticket.item_name }}</div>
                    <div class="font-mono text-xs-medium text-ink-gray-5">{{ ticket.serial_no }}</div>
                  </div>
                  <StatusBadge :value="state === 'Complete' ? ticket.final_condition : ticket.unit_condition" kind="condition" />
                </div>
                <p class="mt-2 line-clamp-2 text-xs text-ink-gray-6">{{ ticket.issue_description || 'No description' }}</p>
                <div class="mt-2.5 flex items-center justify-between text-[11px] text-ink-gray-5 border-t border-outline-gray-1 pt-2">
                  <span class="font-mono">{{ ticket.name }}</span>
                  <span :title="fullDate(ticket.modified)">{{ timeAgo(ticket.modified) }}</span>
                </div>
              </button>
            </li>
            <li v-if="!board.columns[state].length" class="rounded-lg border border-dashed border-outline-gray-3 px-3 py-8 text-center text-xs text-ink-gray-5 bg-surface-base/40">
              {{ EMPTY[state] }}
            </li>
          </ul>
        </section>
      </div>
    </template>

    <section v-if="reports.length" class="rounded-lg border border-outline-gray-2 bg-surface-base">
      <header class="border-b border-outline-gray-1 px-4 py-2.5 text-base-medium text-ink-gray-9">Recent damage reports</header>
      <ul class="divide-y divide-outline-gray-1">
        <li v-for="report in reports" :key="report.name">
          <a :href="`/desk/rental-damage-report/${encodeURIComponent(report.name)}`" target="_blank" class="flex items-center justify-between gap-3 px-4 py-2.5 hover:bg-surface-gray-2">
            <span class="min-w-0">
              <span class="block truncate text-base text-ink-gray-9">{{ report.venue || report.name }}</span>
              <span class="block text-sm text-ink-gray-6">{{ report.name }} · {{ report.lines }} item{{ report.lines === 1 ? '' : 's' }}</span>
            </span>
            <span class="shrink-0 text-sm text-ink-gray-5">{{ report.posting_date }}</span>
          </a>
        </li>
      </ul>
    </section>

    <DamageReportDialog v-model="flagOpen" @created="afterChange" />

    <Dialog v-model="ticketOpen" :options="{ title: detail ? detail.ticket.name : 'Ticket', size: 'lg' }">
      <template #body-content>
        <div v-if="detail" class="grid gap-3 text-sm">
          <div class="flex flex-wrap items-center gap-2">
            <StatusBadge :value="detail.ticket.workflow_state" kind="ticket" size="md" />
            <StatusBadge v-if="detail.unit" :value="detail.unit.condition" kind="condition" size="md" />
          </div>

          <div v-if="detail.unit" class="grid gap-0.5">
            <router-link
              :to="{ name: 'unit', params: { name: detail.unit.name } }"
              class="font-mono text-base-medium text-ink-blue-7 hover:underline"
              @click="ticketOpen = false"
            >
              {{ detail.unit.serial_no }}
            </router-link>
            <span class="text-base text-ink-gray-7">{{ detail.unit.item_name }}</span>
          </div>

          <div class="whitespace-pre-line rounded-md bg-surface-gray-1 px-3 py-2 text-ink-gray-8">{{ detail.ticket.issue_description || 'No description' }}</div>

          <div v-if="detail.ticket.workflow_state === 'Complete'" class="rounded-md bg-surface-green-2 px-3 py-2">
            <div class="text-xs text-ink-green-8">Finished — {{ detail.ticket.final_condition }} · {{ detail.ticket.maintained_by }}</div>
            <div class="text-ink-gray-8">{{ detail.ticket.maintenance_result || 'No notes' }}</div>
          </div>

          <template v-if="detail.ticket.workflow_state === 'In Repair' && detail.can.write">
            <div class="grid gap-1">
              <span class="text-ink-gray-6">Result of the repair</span>
              <div class="grid grid-cols-2 gap-2">
                <button v-for="option in FINALS" :key="option.value" class="rounded-lg border px-3 py-2 text-left" :class="final === option.value ? 'border-outline-blue-4 bg-surface-blue-2' : 'border-outline-gray-2 hover:border-outline-gray-4'" @click="final = option.value">
                  <div class="font-medium text-ink-gray-9">{{ option.label }}</div>
                  <div class="text-xs text-ink-gray-5">{{ option.hint }}</div>
                </button>
              </div>
            </div>
            <FormControl v-model="result" type="textarea" :rows="3" label="What was done" placeholder="Parts replaced, cleaning done…" />
          </template>

          <div class="mt-1 flex justify-end gap-2">
            <Button label="Close" @click="ticketOpen = false" />
            <Button v-if="detail.ticket.workflow_state === 'Attention Required' && detail.can.write" variant="solid" label="Send to repair" :loading="busy" @click="start" />
            <Button v-if="detail.ticket.workflow_state === 'In Repair' && detail.can.write" variant="solid" label="Complete repair" :loading="busy" @click="finish" />
          </div>
        </div>
      </template>
    </Dialog>
  </PageFrame>
</template>

<script setup>
import { inject, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { Button, Dialog, FormControl, toast } from 'frappe-ui'
import DamageReportDialog from '../components/DamageReportDialog.vue'
import Icon from '../components/Icon.vue'
import PageFrame from '../components/PageFrame.vue'
import StatusBadge from '../components/StatusBadge.vue'
import { api, readError } from '../api'
import { fullDate, timeAgo } from '../format'

const DOT = { 'Attention Required': 'bg-surface-red-9', 'In Repair': 'bg-surface-blue-9', Complete: 'bg-surface-green-9' }
const EMPTY = {
  'Attention Required': 'No new problems.',
  'In Repair': 'Nothing being repaired right now.',
  Complete: 'No finished repairs yet.',
}
const FINALS = [
  { value: 'OK', label: 'Repaired', hint: 'Back in service as OK' },
  { value: 'Scrapped', label: 'Scrapped', hint: 'Beyond repair' },
]

const route = useRoute()
const { refreshSummary } = inject('rental')

const board = ref(null)
const failure = ref('')
const activeMobileState = ref('Attention Required')
const flagOpen = ref(route.query.flag === '1')
const ticketOpen = ref(false)
const detail = ref(null)
const final = ref('OK')
const result = ref('')
const busy = ref(false)
const reports = ref([])

async function load() {
  try {
    board.value = await api.board()
    reports.value = (await api.listDamageReports({ page_length: 8 })).rows
    failure.value = ''
    if (board.value?.states?.length && !board.value.states.includes(activeMobileState.value)) {
      activeMobileState.value = board.value.states[0]
    }
  } catch (err) {
    failure.value = readError(err)
  }
}

async function openTicket(name) {
  try {
    detail.value = await api.getTicket(name)
    final.value = 'OK'
    result.value = ''
    ticketOpen.value = true
  } catch (err) {
    toast.error(readError(err))
  }
}

async function run(request, message) {
  busy.value = true
  try {
    detail.value = await request()
    toast.success(message)
    await afterChange()
  } catch (err) {
    toast.error(readError(err))
  } finally {
    busy.value = false
  }
}

const start = () => run(() => api.startRepair(detail.value.ticket.name), 'Sent to repair')
const finish = () =>
  run(() => api.completeTicket({ name: detail.value.ticket.name, final_condition: final.value, maintenance_result: result.value }), 'Repair completed')

async function afterChange() {
  await load()
  refreshSummary()
}

onMounted(load)
</script>
