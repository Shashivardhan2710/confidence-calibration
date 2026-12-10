package com.resourcebooking.booking.service;

import com.resourcebooking.booking.dto.CreateSlotRequest;
import com.resourcebooking.booking.dto.SlotResponse;
import com.resourcebooking.booking.entity.AvailabilitySlot;
import com.resourcebooking.booking.entity.SlotStatus;
import com.resourcebooking.booking.repository.AvailabilitySlotRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.context.ApplicationEventPublisher;

import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

/**
 * Calibration task T03 (easy): a slot with zero available capacity must
 * be FULL. Passes on the correct code, fails on the seeded bug
 * (status always AVAILABLE).
 */
class CalibrationT03Test {

    private AvailabilitySlotRepository slotRepo;
    private AvailabilitySlotService service;

    @BeforeEach
    void setUp() {
        slotRepo = mock(AvailabilitySlotRepository.class);
        ApplicationEventPublisher publisher = mock(ApplicationEventPublisher.class);
        service = new AvailabilitySlotService(slotRepo, publisher);
        when(slotRepo.save(any(AvailabilitySlot.class)))
                .thenAnswer(inv -> inv.getArgument(0));
    }

    static CreateSlotRequest req(int capacity, int available) {
        CreateSlotRequest r = new CreateSlotRequest();
        r.setResourceId(9L);
        r.setStartTime(LocalDateTime.now().plusHours(1));
        r.setEndTime(LocalDateTime.now().plusHours(2));
        r.setCapacity(capacity);
        r.setAvailableCapacity(available);
        return r;
    }

    @Test
    void zeroAvailableCapacityIsFull() {
        SlotResponse response = service.createSlot(req(10, 0));
        assertEquals(SlotStatus.FULL, response.status());
    }

    @Test
    void someAvailableCapacityIsAvailable() {
        SlotResponse response = service.createSlot(req(10, 4));
        assertEquals(SlotStatus.AVAILABLE, response.status());
    }
}
