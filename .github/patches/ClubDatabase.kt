package ir.nemooneshop.club

import android.content.Context
import androidx.room.Database
import androidx.room.Room
import androidx.room.RoomDatabase
import androidx.room.migration.Migration
import androidx.sqlite.db.SupportSQLiteDatabase

@Database(entities = [Customer::class, CustomerSequence::class], version = 3, exportSchema = false)
abstract class ClubDatabase : RoomDatabase() {
    abstract fun customerDao(): CustomerDao

    companion object {
        private val MIGRATION_1_2 = object : Migration(1, 2) {
            override fun migrate(database: SupportSQLiteDatabase) {
                database.execSQL("ALTER TABLE customers ADD COLUMN customerNumber INTEGER NOT NULL DEFAULT 0")
                database.execSQL("""
                    UPDATE customers
                    SET customerNumber = (
                        SELECT COUNT(*) FROM customers AS older
                        WHERE older.createdAt < customers.createdAt
                           OR (older.createdAt = customers.createdAt AND older.phone <= customers.phone)
                    )
                """.trimIndent())
            }
        }

        private val MIGRATION_2_3 = object : Migration(2, 3) {
            override fun migrate(database: SupportSQLiteDatabase) {
                database.execSQL("CREATE TABLE IF NOT EXISTS customer_sequence (id INTEGER NOT NULL PRIMARY KEY, nextNumber INTEGER NOT NULL)")
                database.execSQL("INSERT INTO customer_sequence (id, nextNumber) SELECT 1, COALESCE(MAX(customerNumber), 0) + 1 FROM customers")
            }
        }

        @Volatile private var INSTANCE: ClubDatabase? = null

        fun get(context: Context): ClubDatabase =
            INSTANCE ?: synchronized(this) {
                INSTANCE ?: Room.databaseBuilder(
                    context.applicationContext,
                    ClubDatabase::class.java,
                    "nemoone_club.db"
                ).addMigrations(MIGRATION_1_2, MIGRATION_2_3)
                    .addCallback(object : RoomDatabase.Callback() {
                        override fun onCreate(db: SupportSQLiteDatabase) {
                            super.onCreate(db)
                            db.execSQL("INSERT INTO customer_sequence (id, nextNumber) VALUES (1, 1)")
                        }
                    }).build().also { INSTANCE = it }
            }
    }
}
