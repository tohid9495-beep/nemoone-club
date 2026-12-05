package ir.nemooneshop.club

import android.content.ContentValues
import android.content.Context
import android.net.Uri
import android.os.Build
import android.provider.MediaStore
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject

object CustomerBackup {
    private const val FILE_NAME = "nemoone-club-backup.json"
    private const val FOLDER = "Download/NemooneClubBackup"

    suspend fun restore(context: Context, dao: CustomerDao) = withContext(Dispatchers.IO) {
        val uri = findBackup(context) ?: return@withContext
        val raw = context.contentResolver.openInputStream(uri)?.bufferedReader()?.use { it.readText() }
            ?: return@withContext
        val root = JSONObject(raw)
        val customers = root.optJSONArray("customers") ?: JSONArray()
        var highestNumber = 0
        for (i in 0 until customers.length()) {
            val item = customers.optJSONObject(i) ?: continue
            val phone = item.optString("phone")
            if (!phone.matches(Regex("^09\\d{9}$"))) continue
            val number = item.optInt("customerNumber", 0)
            if (number <= 0) continue
            highestNumber = maxOf(highestNumber, number)
            dao.upsert(
                Customer(
                    phone = phone,
                    name = item.optString("name"),
                    createdAt = item.optLong("createdAt", System.currentTimeMillis()),
                    lastSmsAt = if (item.isNull("lastSmsAt")) null else item.optLong("lastSmsAt"),
                    customerNumber = number
                )
            )
        }
        dao.ensureNextCustomerNumberAtLeast(root.optInt("nextCustomerNumber", highestNumber + 1))
    }

    suspend fun save(context: Context, dao: CustomerDao, customers: List<Customer>) = withContext(Dispatchers.IO) {
        val array = JSONArray()
        customers.forEach { customer ->
            array.put(JSONObject().apply {
                put("phone", customer.phone)
                put("name", customer.name)
                put("createdAt", customer.createdAt)
                put("lastSmsAt", customer.lastSmsAt ?: JSONObject.NULL)
                put("customerNumber", customer.customerNumber)
            })
        }
        val root = JSONObject()
            .put("format", "NemooneClubBackup")
            .put("version", 2)
            .put("nextCustomerNumber", dao.peekNextCustomerNumber())
            .put("customers", array)
        val resolver = context.contentResolver
        val existing = findBackup(context)
        val uri = if (existing != null) {
            existing
        } else {
            val values = ContentValues().apply {
                put(MediaStore.MediaColumns.DISPLAY_NAME, FILE_NAME)
                put(MediaStore.MediaColumns.MIME_TYPE, "application/json")
                if (Build.VERSION.SDK_INT >= 29) {
                    put(MediaStore.MediaColumns.RELATIVE_PATH, FOLDER)
                    put(MediaStore.MediaColumns.IS_PENDING, 1)
                }
            }
            resolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values) ?: return@withContext
        }
        resolver.openOutputStream(uri, "wt")?.bufferedWriter()?.use { it.write(root.toString(2)) }
        if (Build.VERSION.SDK_INT >= 29) {
            resolver.update(uri, ContentValues().apply { put(MediaStore.MediaColumns.IS_PENDING, 0) }, null, null)
        }
    }

    private fun findBackup(context: Context): Uri? {
        val projection = arrayOf(MediaStore.MediaColumns._ID)
        val selection = MediaStore.MediaColumns.DISPLAY_NAME + "=? AND " +
            MediaStore.MediaColumns.RELATIVE_PATH + "=?"
        val args = arrayOf(FILE_NAME, FOLDER + "/")
        context.contentResolver.query(
            MediaStore.Downloads.EXTERNAL_CONTENT_URI, projection, selection, args,
            MediaStore.MediaColumns.DATE_MODIFIED + " DESC"
        )?.use { cursor ->
            if (cursor.moveToFirst()) {
                return Uri.withAppendedPath(
                    MediaStore.Downloads.EXTERNAL_CONTENT_URI,
                    cursor.getLong(0).toString()
                )
            }
        }
        return null
    }
}
