from pathlib import Path

root = Path("app/src/main/java/ir/nemooneshop/club")
patch = Path(".github/patches")
for name in ("Customer.kt", "CustomerSequence.kt", "CustomerDao.kt", "ClubDatabase.kt", "CustomerBackup.kt"):
    (root / name).write_text((patch / name).read_text())

p = root / "MainActivity.kt"
s = p.read_text()

activity_import = "import androidx.lifecycle.lifecycleScope"
if s.count(activity_import) != 1:
    raise SystemExit("Could not locate lifecycle import")
s = s.replace(activity_import, activity_import + "\nimport androidx.activity.result.contract.ActivityResultContracts", 1)

class_anchor = "class MainActivity : AppCompatActivity() {"
picker_property = """class MainActivity : AppCompatActivity() {
    private val backupPicker = registerForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) {
            lifecycleScope.launch {
                try {
                    val restoredCount = CustomerBackup.restoreFromUri(this@MainActivity, dao, uri)
                    runOnUiThread {
                        statusText.text = "بازیابی انجام شد؛ $restoredCount مشتری از فایل پشتیبان وارد شد."
                        Toast.makeText(this@MainActivity, "$restoredCount مشتری بازیابی شد.", Toast.LENGTH_LONG).show()
                    }
                } catch (e: Exception) {
                    runOnUiThread {
                        statusText.text = "بازیابی ناموفق بود: " + (e.localizedMessage ?: "فایل معتبر نیست")
                        Toast.makeText(this@MainActivity, "فایل پشتیبان قابل بازیابی نیست.", Toast.LENGTH_LONG).show()
                    }
                }
            }
        }
    }
"""
if s.count(class_anchor) != 1:
    raise SystemExit("Could not locate MainActivity class")
s = s.replace(class_anchor, picker_property, 1)

status_anchor = """        layout.addView(statusText)

        label("مدیریت مشتریان")"""
restore_button = """        layout.addView(statusText)

        val restoreBackupButton = Button(this).apply {
            text = "بازیابی فایل پشتیبان"
            isAllCaps = false
            textSize = 15f
        }
        layout.addView(restoreBackupButton, LinearLayout.LayoutParams(-1, dp(50)))
        restoreBackupButton.setOnClickListener {
            backupPicker.launch(arrayOf("application/json", "text/json", "*/*"))
        }

        label("مدیریت مشتریان")"""
if s.count(status_anchor) != 1:
    raise SystemExit("Could not locate status text insertion point")
s = s.replace(status_anchor, restore_button, 1)

old = """        lifecycleScope.launch {
            dao.observeAll().collect { customers ->
                allCustomers = customers
                selectedPhones.retainAll(customers.map { it.phone }.toSet())
                renderCustomers()
            }
        }"""
new = """        lifecycleScope.launch {
            var backupRestored = false
            try {
                backupRestored = CustomerBackup.restore(this@MainActivity, dao)
                runOnUiThread {
                    statusText.text = if (backupRestored) "بازیابی پشتیبان انجام شد." else "فایل پشتیبان در پوشه دانلود پیدا نشد."
                }
            } catch (e: Exception) {
                runOnUiThread { statusText.text = "بازیابی پشتیبان انجام نشد: " + (e.localizedMessage ?: "خطای نامشخص") }
            }
            dao.observeAll().collect { customers ->
                allCustomers = customers
                selectedPhones.retainAll(customers.map { it.phone }.toSet())
                renderCustomers()
                // Never overwrite a potentially recoverable backup with the initial empty
                // Room emission when backup discovery has not succeeded.
                if (backupRestored || customers.isNotEmpty()) {
                    try {
                        CustomerBackup.save(this@MainActivity, dao, customers)
                    } catch (_: Exception) {
                        // Keep the existing backup if external-storage access fails.
                    }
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
                    val requested = customer.customerNumber
                    val numberAlreadyUsed = requested > 0 && allCustomers.any {
                        it.customerNumber == requested && it.phone != customer.phone
                    }
                    val stableNumber = if (requested > 0 && !numberAlreadyUsed) requested
                        else dao.nextCustomerNumber()
                    dao.ensureNextCustomerNumberAtLeast(stableNumber + 1)
                    val inserted = dao.insert(customer.copy(customerNumber = stableNumber))
                    if (inserted != -1L) added++ else skipped++
                } else skipped++"""
if s.count(old_import) != 1:
    raise SystemExit("Could not locate clipboard import insert")
s = s.replace(old_import, new_import, 1)

old_insert = 'if (existing == null) dao.insert(Customer(phone = phone, name = name))'
new_insert = 'if (existing == null) dao.insert(Customer(phone = phone, name = name, customerNumber = dao.nextCustomerNumber()))'
if s.count(old_insert) != 1:
    raise SystemExit("Could not locate new-customer insert")
s = s.replace(old_insert, new_insert, 1)

old_row_color = """                textSize = 14f
                isChecked = selectedPhones.contains(customer.phone)"""
new_row_color = """                textSize = 14f
                setTextColor(if (customer.lastSmsAt == null) 0xFFFF9800.toInt() else 0xFF000000.toInt())
                isChecked = selectedPhones.contains(customer.phone)"""
if s.count(old_row_color) != 1:
    raise SystemExit("Could not uniquely locate customer checkbox text style")
s = s.replace(old_row_color, new_row_color, 1)

p.write_text(s)
print("Patched MainActivity and copied database, entity, DAO, and backup sources.")
