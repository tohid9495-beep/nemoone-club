package ir.nemooneshop.club

import androidx.room.Entity
import androidx.room.PrimaryKey

@Entity(tableName = "customers")
data class Customer(
    @PrimaryKey val phone: String,
    val name: String,
    val createdAt: Long = System.currentTimeMillis(),
    val lastSmsAt: Long? = null,
    val customerNumber: Int = 0
)
