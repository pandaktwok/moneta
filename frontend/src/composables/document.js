import { ref } from 'vue'
import { call, toast } from 'frappe-ui'

export const showCreateDocumentModal = ref(false)
export const createDocumentDoctype = ref('')
export const createDocumentData = ref({})
export const createDocumentCallback = ref(null)

async function shouldCreateProductInERPNext() {
  try {
    const [enabled, syncProducts] = await Promise.all([
      getERPNextSetting('enabled'),
      getERPNextSetting('sync_products'),
    ])
    return !!enabled && !!syncProducts
  } catch {
    return false
  }
}

function getERPNextSetting(field) {
  return call('frappe.client.get_single_value', {
    doctype: 'ERPNext CRM Settings',
    field,
  })
}

async function createFundingTag(value, callback) {
  const name = typeof value === 'string' ? value.trim() : ''
  if (!name) {
    toast.info(__('Type the tag name in the field and click to create it.'))
    return
  }
  try {
    const doc = await call('frappe.client.insert', {
      doc: { doctype: 'Panda Funding Tag', tag_name: name },
    })
    callback?.(doc)
  } catch (error) {
    toast.error(error?.messages?.[0] || __('Could not create the tag.'))
  }
}

export async function createDocument(doctype, obj, close, callback) {
  if (!doctype) return
  if (doctype === 'CRM Product' && (await shouldCreateProductInERPNext())) {
    close?.()
    toast.info(__('Create products as Items in ERPNext'))
    window.open('/app/item/new', '_blank')
    return
  }
  close?.()
  // a tag nasce direto do que foi digitado no campo
  if (doctype === 'Panda Funding Tag') return createFundingTag(obj, callback)
  createDocumentDoctype.value = doctype
  createDocumentData.value = obj || {}
  createDocumentCallback.value = callback || null
  showCreateDocumentModal.value = true
}
