<template>
  <Dialog v-model="open" :options="{ title: 'Report damage', size: '2xl' }">
    <template #body-content>
      <div class="grid gap-4 text-sm">
        <FormControl v-model="venue" label="Event or venue (optional)" placeholder="Where did it happen?" />

        <div v-if="candidates.length">
          <div class="mb-1.5 text-ink-gray-6">Units in this movement: tap the damaged ones</div>
          <div class="flex flex-wrap gap-1.5">
            <Button
              v-for="unit in candidates"
              :key="unit.serial_no"
              :label="unit.serial_no"
              :variant="has(unit.serial_no) ? 'solid' : 'subtle'"
              :theme="has(unit.serial_no) ? 'red' : 'gray'"
              @click="toggle(unit)"
            />
          </div>
        </div>

        <div class="grid gap-2 sm:grid-cols-2">
          <div class="flex items-end gap-2">
            <TextInput v-model="code" class="flex-1 font-mono" placeholder="Scan or type a serial" @keydown.enter.prevent="addSerial" />
            <Button label="Add unit" :disabled="!code.trim()" :loading="looking" @click="addSerial" />
          </div>
          <div class="flex items-end gap-2">
            <div class="flex-1"><LinkPicker v-model="itemCode" doctype="Item" :filters="COUNTED" placeholder="Counted item…" /></div>
            <TextInput v-model="qty" type="number" min="1" class="w-16" aria-label="Quantity" />
            <Button label="Add" :disabled="!itemCode" @click="addCounted" />
          </div>
        </div>

        <ul v-if="rows.length" class="divide-y divide-outline-gray-1 rounded-lg border border-outline-gray-2">
          <li v-for="(row, index) in rows" :key="row.serial_no || row.item_code" class="grid gap-2 p-3 sm:grid-cols-[minmax(0,1fr)_9rem_minmax(0,1.4fr)_auto] sm:items-center">
            <div class="min-w-0">
              <div class="truncate text-base-medium text-ink-gray-9">{{ row.serial_no || `${row.item_code} × ${row.qty}` }}</div>
              <div class="truncate text-sm text-ink-gray-6">{{ row.item_name }}</div>
            </div>
            <Select v-model="row.condition" :options="CONDITIONS" />
            <TextInput v-model="row.description" placeholder="What happened?" />
            <Button icon="lucide-x" variant="ghost" :aria-label="`Remove ${row.serial_no || row.item_code}`" @click="rows.splice(index, 1)" />
          </li>
        </ul>
        <p v-else class="rounded-lg bg-surface-gray-1 px-3 py-6 text-center text-ink-gray-5">Add the damaged units or counted items.</p>

        <p class="text-p-sm text-ink-gray-6">Each unit gets its own repair ticket. Counted items move from the store to the repair warehouse.</p>
        <div class="flex justify-end gap-2">
          <Button label="Cancel" @click="open = false" />
          <Button variant="solid" :label="rows.length ? `Report ${rows.length} item${rows.length === 1 ? '' : 's'}` : 'Report'" :disabled="!rows.length" :loading="busy" @click="submit" />
        </div>
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { Button, Dialog, FormControl, Select, TextInput, toast } from 'frappe-ui'
import LinkPicker from './LinkPicker.vue'
import { api, readError } from '../api'

const props = defineProps({
  modelValue: Boolean,
  // units of a check-in to pick from, [{ serial_no, item_name }]
  candidates: { type: Array, default: () => [] },
  sourceMovement: String,
  defaultVenue: String,
})
const emit = defineEmits(['update:modelValue', 'created'])
const open = computed({ get: () => props.modelValue, set: (v) => emit('update:modelValue', v) })

const CONDITIONS = ['Damaged', 'Need Cleaning'].map((value) => ({ label: value, value }))
const COUNTED = { is_stock_item: 1, has_serial_no: 0, disabled: 0 }

const rows = ref([])
const venue = ref('')
const code = ref('')
const itemCode = ref('')
const qty = ref(1)
const looking = ref(false)
const busy = ref(false)

watch(open, (isOpen) => {
  if (!isOpen) return
  rows.value = []
  venue.value = props.defaultVenue || ''
})

const has = (serial) => rows.value.some((row) => row.serial_no === serial)
const blank = () => ({ condition: 'Damaged', description: '' })

function toggle(unit) {
  if (has(unit.serial_no)) rows.value = rows.value.filter((row) => row.serial_no !== unit.serial_no)
  else rows.value.push({ ...blank(), serial_no: unit.serial_no, item_name: unit.item_name })
}

async function addSerial() {
  const value = code.value.trim()
  if (!value) return
  looking.value = true
  try {
    const unit = await api.findUnit(value)
    if (!unit) return toast.error(`No unit with serial ${value}`)
    if (!has(unit.serial_no)) rows.value.push({ ...blank(), serial_no: unit.serial_no, item_name: unit.item_name })
    code.value = ''
  } catch (err) {
    toast.error(readError(err))
  } finally {
    looking.value = false
  }
}

function addCounted() {
  const existing = rows.value.find((row) => !row.serial_no && row.item_code === itemCode.value)
  if (existing) existing.qty += Number(qty.value) || 1
  else rows.value.push({ ...blank(), item_code: itemCode.value, qty: Number(qty.value) || 1 })
  itemCode.value = ''
  qty.value = 1
}

async function submit() {
  busy.value = true
  try {
    const name = await api.createDamageReport({ items: rows.value, venue: venue.value || undefined, source_movement: props.sourceMovement })
    toast.success(`Damage report ${name} saved`)
    open.value = false
    emit('created', name)
  } catch (err) {
    toast.error(readError(err))
  } finally {
    busy.value = false
  }
}
</script>
