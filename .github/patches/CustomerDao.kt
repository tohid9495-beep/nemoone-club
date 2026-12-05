package ir.nemooneshop.club

import androidx.room.Dao
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.Query
import kotlinx.coroutines.flow.Flow

@Dao
interface CustomerDao {
    @Query("SELECT * FROM customers ORDER BY customerNumber ASC")
    fun observeAll(): Flow<List<Customer>>

    @Query("SELECT * FROM customers WHERE phone = :phone LIMIT 1")
    suspend fun find(phone: String): Customer?

    @Query("SELECT COALESCE(MAX(customerNumber), 0) + 1 FROM customers")
    suspend fun nextCustomerNumber(): Int

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsert(customer: Customer)

    @Insert(onConflict = OnConflictStrategy.IGNORE)
    suspend fun insert(customer: Customer): Long

    @Query("UPDATE customers SET name = :name WHERE phone = :phone")
    suspend fun updateName(phone: String, name: String)

    @Query("UPDATE customers SET phone = :newPhone, name = :name WHERE phone = :oldPhone")
    suspend fun updateCustomer(oldPhone: String, newPhone: String, name: String)

    @Query("UPDATE customers SET lastSmsAt = :time WHERE phone = :phone")
    suspend fun updateLastSms(phone: String, time: Long)

    @Query("DELETE FROM customers WHERE phone = :phone")
    suspend fun delete(phone: String)
}
