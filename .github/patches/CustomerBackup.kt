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
    private const val FILE_PREFIX = "nemoone-club-backup"
    private const val FILE_NAME = "nemoone-club-backup.json"
    private const val FOLDER = "Download/NemooneClubBackup"

    suspend fun restore(context: Context, dao: CustomerDao) = withContext(Dispatchers.IO) {
        val uri = findBackup(context) ?: return@withContext
        val raw = context.contentResolver.openInputStream(uri)?.bufferedReader()?.use { it.readText() }
            ?: return@withContext
        val root = JSONObject(raw)
        if (root.optString("format") != "NemooneClubBackup") return@withContext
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
        dao.ensureNextCustomerNumberAtLeast(maxOf(root.optInt("nextCustomerNumber", highestNumber + 1), highestNumber + 1))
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

    // Do not require an exact RELATIVE_PATH: Android file managers and MediaStore
    // can expose Downloads subfolders differently. Also accept Android's numbered
    // duplicate names, then select the most complete valid backup.
    private fun findBackup(context: Context): Uri? {
        val projection = arrayOf(
            MediaStore.MediaColumns._ID,
            MediaStore.MediaColumns.DATE_MODIFIED
        )
        val selection = MediaStore.MediaColumns.DISPLAY_NAME + " LIKE ?"
        val args = arrayOf("$FILE_PREFIX%.json")
        val candidates = mutableListOf<Pair<Uri, Pair<Int, Long>>>()
        context.contentResolver.query(
            MediaStore.Downloads.EXTERNAL_CONTENT_URI, projection, selection, args,
            MediaStore.MediaColumns.DATE_MODIFIED + " DESC"
        )?.use { cursor ->
            val idColumn = cursor.getColumnIndexOrThrow(MediaStore.MediaColumns._ID)
            val dateColumn = cursor.getColumnIndexOrThrow(MediaStore.MediaColumns.DATE_MODIFIED)
            while (cursor.moveToNext()) {
                val uri = Uri.withAppendedPath(
                    MediaStore.Downloads.EXTERNAL_CONTENT_URI,
                    cursor.getLong(idColumn).toString()
                )
                try {
                    val raw = context.contentResolver.openInputStream(uri)?.bufferedReader()?.use { it.readText() }
                        ?: continue
                    val root = JSONObject(raw)
                    if (root.optString("format") != "NemooneClubBackup") continue
                    val count = root.optJSONArray("customers")?.length() ?: 0
                    candidates.add(uri to (count to cursor.getLong(dateColumn)))
                } catch (_: Exception) {
                    // Ignore incomplete or unrelated files with a similar name.
                }
            }
        }
        return candidates.maxWithOrNull(
            compareBy<Pair<Uri, Pair<Int, Long>>> { it.second.first }
                .thenBy { it.second.second }
        )?.first
    }
}
