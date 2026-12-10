package com.resourcebooking.booking.dto;

import com.resourcebooking.booking.entity.AvailabilitySlot;
import com.resourcebooking.booking.entity.SlotStatus;
import org.junit.jupiter.api.Test;

import java.lang.reflect.Field;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Calibration task T09 (easy): SlotResponse must report the slot's actual
 * available capacity. Passes on the correct code, fails on the seeded bug
 * (availableCapacity mapped from total capacity).
 */
class CalibrationT09Test {

    static void setId(AvailabilitySlot s, long id) {
        try {
            Field f = AvailabilitySlot.class.getDeclaredField("id");
            f.setAccessible(true);
            f.set(s, id);
        } catch (Exception e) {
            throw new RuntimeException(e);
        }
    }

    @Test
    void responseMapsAllFields() {
        AvailabilitySlot s = new AvailabilitySlot();
        setId(s, 5L);
        s.setResourceId(9L);
        s.setStartTime(LocalDateTime.now().plusHours(1));
        s.setEndTime(LocalDateTime.now().plusHours(2));
        s.setCapacity(10);
        s.setAvailableCapacity(4);
        s.setStatus(SlotStatus.AVAILABLE);

        SlotResponse r = SlotResponse.from(s);

        assertEquals(5L, r.id());
        assertEquals(9L, r.resourceId());
        assertEquals(10, r.capacity());
        assertEquals(4, r.availableCapacity());
        assertEquals(SlotStatus.AVAILABLE, r.status());
    }
}
