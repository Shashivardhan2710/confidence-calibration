package com.resourcebooking.booking.dto;

import com.resourcebooking.booking.entity.Booking;
import com.resourcebooking.booking.entity.BookingStatus;
import org.junit.jupiter.api.Test;

import java.lang.reflect.Field;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Calibration task T08 (easy): BookingResponse must map slotId and quantity
 * to the right fields. Passes on the correct code, fails on the seeded bug
 * (slotId and quantity swapped).
 */
class CalibrationT08Test {

    static void setId(Booking b, long id) {
        try {
            Field f = Booking.class.getDeclaredField("id");
            f.setAccessible(true);
            f.set(b, id);
        } catch (Exception e) {
            throw new RuntimeException(e);
        }
    }

    @Test
    void responseMapsAllFields() {
        Booking b = new Booking();
        setId(b, 42L);
        b.setBookingReference("ref-1");
        b.setUserId(1L);
        b.setSlotId(5L);
        b.setQuantity(3);
        b.setStatus(BookingStatus.CONFIRMED);

        BookingResponse r = BookingResponse.from(b);

        assertEquals(42L, r.id());
        assertEquals("ref-1", r.bookingReference());
        assertEquals(1L, r.userId());
        assertEquals(5L, r.slotId());
        assertEquals(3, r.quantity());
        assertEquals(BookingStatus.CONFIRMED, r.status());
    }
}
