from pathlib import Path

root = Path("app/src/main/java/ir/nemooneshop/club")
patch = Path(".github/patches")
for name in ("Customer.kt", "CustomerDao.kt", "ClubDatabase.kt", "CustomerBackup.kt"):
    (root / name).write_text((patch / name).read_text())

p = root / "MainActivity.kt"
s = p.read_text()
old = """        lifecycleScope.launch {
            dao.observeAll().collect { customers ->
                allCustomers = customers
                selectedPhones.retainAll(customers.map { it.phone }.toSet())
                renderCustomers()
            }
        }"""
new = """        lifecycleScope.launch {
            try {
                CustomerBackup.restore(this@MainActivity, dao)
            } catch (e: Exception) {
                runOnUiThread { statusText.text = "بازیابی پشتیبان انجام نشد: " + (e.localizedMessage ?: "خطای نامشخص") }
            }
            dao.observeAll().collect { customers ->
                allCustomers = customers
                selectedPhones.retainAll(customers.map { it.phone }.toSet())
                renderCustomers()
                try {
                    CustomerBackup.save(this@MainActivity, customers)
                } catch (_: Exception) {
                    // Ignore external-storage failures; Room remains the primary database.
                }
            }
        }"""
if s.count(old) != 1:
    raise SystemExit("Could not uniquely locate customer observer")
s = s.replace(old, new, 1)

old_button = """            val deleteButton = Button(this).apply { text = "حذف" }
            row.addView(deleteButton)
            deleteButton.setOnClickListener { confirmDeleteOne(customer) }"""
new_button = """            val editButton = Button(this).apply { text = "ویرایش"; isAllCaps = false }
            row.addView(editButton)
            editButton.setOnClickListener { editCustomer(customer) }"""
if s.count(old_button) != 1:
    raise SystemExit("Could not locate per-row delete button")
s = s.replace(old_button, new_button, 1)

anchor = "    private fun confirmDeleteOne(customer: Customer) {"
edit_method = """    private fun editCustomer(customer: Customer) {
        val editor = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(24, 8, 24, 0)
        }
        val nameField = EditText(this).apply {
            hint = "نام مشتری"
            setSingleLine(true)
            setText(customer.name)
        }
        val phoneField = EditText(this).apply {
            hint = "شماره موبایل"
            inputType = android.text.InputType.TYPE_CLASS_PHONE
            setSingleLine(true)
            setText(customer.phone)
        }
        editor.addView(nameField)
        editor.addView(phoneField)
        val dialog = android.app.AlertDialog.Builder(this)
            .setTitle("ویرایش مشتری شماره " + customer.customerNumber)
            .setView(editor)
            .setNegativeButton("انصراف", null)
            .setPositiveButton("ذخیره", null)
            .create()
        dialog.setOnShowListener {
            dialog.getButton(android.app.AlertDialog.BUTTON_POSITIVE).setOnClickListener {
                val newName = nameField.text.toString().trim()
                val newPhone = phoneField.text.toString().trim().filter { it.isDigit() }
                if (!newPhone.matches(Regex("^09\\\\d{9}$"))) {
                    phoneField.error = "شماره باید ۱۱ رقم و با 09 شروع شود"
                    return@setOnClickListener
                }
                lifecycleScope.launch {
                    val duplicate = dao.find(newPhone)
                    if (duplicate != null && newPhone != customer.phone) {
                        runOnUiThread { phoneField.error = "این شماره برای مشتری دیگری ثبت شده است" }
                    } else {
                        dao.updateCustomer(customer.phone, newPhone, nameField.text.toString().trim())
                        if (selectedPhones.remove(customer.phone)) selectedPhones.add(newPhone)
                        runOnUiThread {
                            statusText.text = "اطلاعات مشتری ویرایش شد؛ شماره ثابت: " + customer.customerNumber
                            dialog.dismiss()
                        }
                    }
                }
            }
        }
        dialog.show()
    }

"""
if s.count(anchor) != 1:
    raise SystemExit("Could not locate delete method insertion point")
s = s.replace(anchor, edit_method + anchor, 1)

s = s.replace("index + 1", "customer.customerNumber", 1)

s = s.replace("to > visible.size", "from > (visible.maxOfOrNull { it.customerNumber } ?: 0)", 1)
s = s.replace(
    "selectedPhones.addAll(visible.subList(from - 1, to).map { it.phone })",
    "selectedPhones.addAll(visible.filter { it.customerNumber in from..to }.map { it.phone })",
    1
)

old_import = """                if (dao.find(customer.phone) == null) {
                    dao.insert(customer)
                    added++
                } else skipped++"""
new_import = """                if (dao.find(customer.phone) == null) {
                    dao.insert(customer.copy(customerNumber = dao.nextCustomerNumber()))
                    added++
                } else skipped++"""
if s.count(old_import) != 1:
    raise SystemExit("Could not locate clipboard import insert")
s = s.replace(old_import, new_import, 1)

old_insert = 'if (existing == null) dao.insert(Customer(phone = phone, name = name))'
new_insert = 'if (existing == null) dao.insert(Customer(phone = phone, name = name, customerNumber = dao.nextCustomerNumber()))'
if s.count(old_insert) != 1:
    raise SystemExit("Could not locate new-customer insert")
s = s.replace(old_insert, new_insert, 1)

p.write_text(s)
print("Patched MainActivity and copied database, entity, DAO, and backup sources.")
 + '{index + 1}. '
new_prefix = 'text = "' + '

s = s.replace("to > visible.size", "from > (visible.maxOfOrNull { it.customerNumber } ?: 0)", 1)
s = s.replace(
    "selectedPhones.addAll(visible.subList(from - 1, to).map { it.phone })",
    "selectedPhones.addAll(visible.filter { it.customerNumber in from..to }.map { it.phone })",
    1
)

old_import = """                if (dao.find(customer.phone) == null) {
                    dao.insert(customer)
                    added++
                } else skipped++"""
new_import = """                if (dao.find(customer.phone) == null) {
                    dao.insert(customer.copy(customerNumber = dao.nextCustomerNumber()))
                    added++
                } else skipped++"""
if s.count(old_import) != 1:
    raise SystemExit("Could not locate clipboard import insert")
s = s.replace(old_import, new_import, 1)

old_insert = 'if (existing == null) dao.insert(Customer(phone = phone, name = name))'
new_insert = 'if (existing == null) dao.insert(Customer(phone = phone, name = name, customerNumber = dao.nextCustomerNumber()))'
if s.count(old_insert) != 1:
    raise SystemExit("Could not locate new-customer insert")
s = s.replace(old_insert, new_insert, 1)

p.write_text(s)
print("Patched MainActivity and copied database, entity, DAO, and backup sources.")
 + '{customer.customerNumber}. '
if s.count(old_prefix) != 1:
    raise SystemExit("Could not locate numbered customer label prefix")
s = s.replace(old_prefix, new_prefix, 1)

s = s.replace("to > visible.size", "from > (visible.maxOfOrNull { it.customerNumber } ?: 0)", 1)
s = s.replace(
    "selectedPhones.addAll(visible.subList(from - 1, to).map { it.phone })",
    "selectedPhones.addAll(visible.filter { it.customerNumber in from..to }.map { it.phone })",
    1
)

old_import = """                if (dao.find(customer.phone) == null) {
                    dao.insert(customer)
                    added++
                } else skipped++"""
new_import = """                if (dao.find(customer.phone) == null) {
                    dao.insert(customer.copy(customerNumber = dao.nextCustomerNumber()))
                    added++
                } else skipped++"""
if s.count(old_import) != 1:
    raise SystemExit("Could not locate clipboard import insert")
s = s.replace(old_import, new_import, 1)

old_insert = 'if (existing == null) dao.insert(Customer(phone = phone, name = name))'
new_insert = 'if (existing == null) dao.insert(Customer(phone = phone, name = name, customerNumber = dao.nextCustomerNumber()))'
if s.count(old_insert) != 1:
    raise SystemExit("Could not locate new-customer insert")
s = s.replace(old_insert, new_insert, 1)

p.write_text(s)
print("Patched MainActivity and copied database, entity, DAO, and backup sources.")
