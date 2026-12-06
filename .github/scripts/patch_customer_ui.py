from pathlib import Path

path = Path("app/src/main/java/ir/nemooneshop/club/MainActivity.kt")
source = path.read_text()

old_message = """        messageInput = EditText(this).apply {
            minLines = 6
            gravity = Gravity.TOP
            setTextIsSelectable(true)
        }
        layout.addView(messageInput, LinearLayout.LayoutParams(-1, -2))

        val saveMessageButton = Button(this).apply { text = "ذخیره متن پیام" }"""
new_message = """        messageInput = EditText(this).apply {
            minLines = 6
            gravity = Gravity.TOP
            setTextIsSelectable(true)
            setPadding(dp(14), dp(12), dp(14), dp(12))
            setBackgroundColor(0xFF2CE0AD.toInt())
            setTextColor(0xFFFFFFFF.toInt())
            setHintTextColor(0xCCFFFFFF.toInt())
        }
        layout.addView(messageInput, LinearLayout.LayoutParams(-1, -2))

        val saveMessageButton = Button(this).apply { text = "ذخیره متن پیام" }"""
if source.count(old_message) != 1:
    raise SystemExit("Message field anchor mismatch")
source = source.replace(old_message, new_message, 1)

old_buttons = """        val sendButton = Button(this).apply {
            text = "ثبت مشتری و ارسال پیامک"
            setBackgroundColor(0xFFD90000.toInt())
            setTextColor(0xFFFFFFFF.toInt())
        }
        layout.addView(sendButton)
        sendButton.setOnClickListener { saveAndSend() }"""
new_buttons = """        val customerActionRow = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER
        }
        val saveCustomerButton = Button(this).apply {
            text = "ثبت مشتری"
            isAllCaps = false
            setTextColor(0xFFFFFFFF.toInt())
            backgroundTintList = android.content.res.ColorStateList.valueOf(0xFF2E8B57.toInt())
            minHeight = dp(50)
        }
        val sendButton = Button(this).apply {
            text = "ثبت مشتری و ارسال پیامک"
            isAllCaps = false
            setBackgroundColor(0xFFD90000.toInt())
            setTextColor(0xFFFFFFFF.toInt())
            minHeight = dp(50)
        }
        customerActionRow.addView(saveCustomerButton, LinearLayout.LayoutParams(0, dp(54), 0.85f).apply { marginEnd = dp(8) })
        customerActionRow.addView(sendButton, LinearLayout.LayoutParams(0, dp(54), 1.35f))
        layout.addView(customerActionRow, LinearLayout.LayoutParams(-1, dp(60)))
        saveCustomerButton.setOnClickListener { saveCustomerOnly() }
        sendButton.setOnClickListener { saveAndSend() }"""
if source.count(old_buttons) != 1:
    raise SystemExit("Customer action buttons anchor mismatch")
source = source.replace(old_buttons, new_buttons, 1)

method_anchor = "    private fun saveAndSend() {"
method = """    private fun saveCustomerOnly() {
        val name = nameInput.text.toString().trim()
        val phone = phoneInput.text.toString().trim().replace(" ", "")
        if (!phone.matches(Regex("^09\\\\d{9}$"))) {
            Toast.makeText(this, "شماره موبایل باید با 09 و 11 رقم باشد.", Toast.LENGTH_LONG).show()
            return
        }
        lifecycleScope.launch {
            val existing = dao.find(phone)
            if (existing == null) {
                dao.insert(Customer(phone = phone, name = name, customerNumber = dao.nextCustomerNumber()))
                runOnUiThread {
                    statusText.text = "مشتری با موفقیت ثبت شد؛ بدون ارسال پیامک."
                    Toast.makeText(this@MainActivity, "مشتری ثبت شد.", Toast.LENGTH_SHORT).show()
                    phoneInput.text.clear()
                    nameInput.text.clear()
                }
            } else {
                if (name.isNotBlank()) dao.updateName(phone, name)
                runOnUiThread {
                    statusText.text = "این شماره قبلاً ثبت شده بود؛ مشتری تکراری ایجاد نشد."
                    Toast.makeText(this@MainActivity, "این مشتری قبلاً ثبت شده است.", Toast.LENGTH_LONG).show()
                }
            }
        }
    }

"""
if source.count(method_anchor) != 1:
    raise SystemExit("Save-only method insertion anchor mismatch")
source = source.replace(method_anchor, method + method_anchor, 1)
path.write_text(source)
print("Updated message styling and added save-only customer action.")
