package ir.nemooneshop.club

import androidx.room.Entity
import androidx.room.PrimaryKey

@Entity(tableName = "customer_sequence")
data class CustomerSequence(
    @PrimaryKey val id: Int = 1,
    val nextNumber: Int
)
