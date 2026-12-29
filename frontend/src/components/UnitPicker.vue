<template>
  <!-- The keyboard way to add units: pick the item, then one unit or a count. Scanning stays the fast way. -->
  <div class="flex flex-wrap items-end gap-2">
    <div class="min-w-48 flex-1">
      <LinkPicker v-model="itemCode" label="Or pick an item" placeholder="Search items…" :search="searchItems" />
    </div>
    <div class="min-w-40 flex-1">
      <LinkPicker v-model="serial" label="Unit" placeholder="Any available" :search="searchUnits" />
    </div>
    <TextInput v-if="!serial" v-model="count" type="number" min="1" class="w-16" aria-label="How many" />
    <Button :disabled="!itemCode && !serial" :loading="busy" @click="add">Add</Button>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import { Button, TextInput, toast } from 'frappe-ui'
import LinkPicker from './LinkPicker.vue'
import { api, readError } from '../api'

const props = defineProps({ transactionType: String, exclude: { type: Array, default: () => [] } })
const emit = defineEmits(['add'])

const itemCode = ref('')
const serial = ref('')
const count = ref(1)
const busy = ref(false)

watch(() => props.transactionType, () => (itemCode.value = serial.value = ''))
watch(itemCode, () => (serial.value = ''))

const searchItems = async (txt) =>
  (await api.eligibleItems(props.transactionType, txt)).map((row) => ({ value: row.value, description: `${row.label} · ${row.units} available` }))

const searchUnits = async (txt) =>
  (await api.eligibleUnits(props.transactionType, { item_code: itemCode.value || undefined, txt }))
    .filter((row) => !props.exclude.includes(row.name))
    .map((row) => ({ value: row.name, description: row.item_name }))

async function add() {
  if (serial.value) {
    emit('add', [serial.value])
    serial.value = ''
    return
  }
  busy.value = true
  try {
    const wanted = Math.max(1, Number(count.value) || 1)
    // ask for extra so units already in the list can be skipped
    const rows = await api.eligibleUnits(props.transactionType, { item_code: itemCode.value, count: wanted + props.exclude.length })
    const picked = rows.map((row) => row.name).filter((name) => !props.exclude.includes(name)).slice(0, wanted)
    if (picked.length < wanted) toast.info(`Only ${picked.length} available`)
    if (picked.length) emit('add', picked)
    count.value = 1
  } catch (err) {
    toast.error(readError(err))
  } finally {
    busy.value = false
  }
}
</script>
