package com.resourcebooking.booking.service;

import com.resourcebooking.booking.dto.CreateSlotRequest;
import com.resourcebooking.booking.dto.SlotResponse;
import com.resourcebooking.booking.entity.AvailabilitySlot;
import com.resourcebooking.booking.repository.AvailabilitySlotRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.context.ApplicationEventPublisher;

import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

/**
 * Calibration task T02 (easy): available capacity must not exceed total
 * capacity. Passes on the correct code, fails on the seeded bug
 * (capacity check removed).
 */
class CalibrationT02Test {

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
    void availableAboveCapacityIsRejected() {
        assertThrows(IllegalArgumentException.class,
                () -> service.createSlot(req(10, 15)));
        verify(slotRepo, never()).save(any(AvailabilitySlot.class));
    }

    @Test
    void availableEqualToCapacityIsAccepted() {
        SlotResponse response = service.createSlot(req(10, 10));
        assertNotNull(response);
        verify(slotRepo, times(1)).save(any(AvailabilitySlot.class));
    }

    @Test
    void availableBelowCapacityIsAccepted() {
        SlotResponse response = service.createSlot(req(10, 4));
        assertNotNull(response);
    }
}
