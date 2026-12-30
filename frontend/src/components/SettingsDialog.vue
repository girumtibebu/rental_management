<template>
  <Dialog v-model="open" :title="`Settings · ${workspace}`" size="xl">
    <template #default>
      <div v-if="!form" class="py-6 text-center text-sm text-ink-gray-5">{{ error || 'Loading…' }}</div>
      <div v-else class="grid gap-4 text-sm">
        <div class="grid grid-cols-2 gap-3">
          <FormControl :model-value="form.company" label="Company" disabled />
          <Select v-model="form.mode" label="Working mode" :options="MODES" />
          <LinkPicker v-model="form.item_group" label="Item group (all its items)" doctype="Item Group" />
          <LinkPicker v-model="form.cost_center" label="Cost center" doctype="Cost Center" :filters="companyFilter" />
          <FormControl v-model="form.hold_days" type="number" min="0" label="Quotation hold (days)" />
        </div>

        <div>
          <div class="mb-2 text-base-medium text-ink-gray-9">Warehouses</div>
          <div class="grid grid-cols-2 gap-3">
            <LinkPicker v-for="w in WAREHOUSES" :key="w.field" v-model="form[w.field]" :label="w.label" doctype="Warehouse" :filters="companyFilter" />
          </div>
        </div>

        <div>
          <div class="mb-1 text-base-medium text-ink-gray-9">People and operators</div>
          <p class="mb-2 text-p-sm text-ink-gray-6">
            Rental Warehouse Operators open only the workspaces that list them. Other people allowed to see {{ form.company }} can open it while this list is empty; once it has names, only those people (and managers) can.
          </p>
          <div class="flex flex-wrap items-center gap-1.5">
            <Badge v-for="user in form.users" :key="user" :label="user" size="lg">
              <template #suffix>
                <button class="lucide-x size-3" :aria-label="`Remove ${user}`" @click="form.users = form.users.filter((u) => u !== user)" />
              </template>
            </Badge>
            <div class="w-56"><LinkPicker v-model="newUser" doctype="User" placeholder="Add a person…" :filters="{ enabled: 1, user_type: 'System User' }" /></div>
          </div>
        </div>

        <div class="flex items-center justify-between gap-2 border-t border-outline-gray-1 pt-3">
          <a :href="`/desk/rental-workspace/${encodeURIComponent(workspace)}`" target="_blank" class="text-sm text-ink-gray-6 hover:text-ink-gray-9">Open full form</a>
          <div class="flex gap-2">
            <Button label="Cancel" @click="open = false" />
            <Button variant="solid" label="Save" :loading="busy" @click="save" />
          </div>
        </div>
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { Badge, Button, Dialog, FormControl, Select, toast } from 'frappe-ui'
import LinkPicker from './LinkPicker.vue'
import { api, readError } from '../api'

const props = defineProps({ modelValue: Boolean, workspace: String })
const emit = defineEmits(['update:modelValue', 'saved'])
const open = computed({ get: () => props.modelValue, set: (v) => emit('update:modelValue', v) })

const MODES = ['Serial First', 'Bulk First'].map((value) => ({ label: value, value }))
const WAREHOUSES = [
  { field: 'store_warehouse', label: 'Store' },
  { field: 'event_warehouse', label: 'At event' },
  { field: 'repair_warehouse', label: 'In repair' },
  { field: 'missing_warehouse', label: 'Missing' },
  { field: 'main_store_warehouse', label: 'Main store (optional)' },
]

const form = ref(null)
const error = ref('')
const busy = ref(false)
const newUser = ref('')
const companyFilter = computed(() => ({ company: form.value?.company }))

watch(open, async (isOpen) => {
  if (!isOpen) return
  form.value = null
  error.value = ''
  try {
    form.value = await api.getWorkspaceSettings(props.workspace)
  } catch (err) {
    error.value = readError(err)
  }
})

watch(newUser, (user) => {
  if (user && !form.value.users.includes(user)) form.value.users = [...form.value.users, user]
  newUser.value = ''
})

async function save() {
  busy.value = true
  try {
    form.value = await api.saveWorkspaceSettings(props.workspace, form.value)
    toast.success('Settings saved')
    emit('saved')
    open.value = false
  } catch (err) {
    toast.error(readError(err))
  } finally {
    busy.value = false
  }
}
</script>
