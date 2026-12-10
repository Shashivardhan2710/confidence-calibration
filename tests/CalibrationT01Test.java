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
 * Calibration task T01 (easy): slots with end time before start time
 * must be rejected. Passes on the correct code, fails on the seeded bug
 * (end/start comparison inverted).
 */
class CalibrationT01Test {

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

    static CreateSlotRequest req(LocalDateTime start, LocalDateTime end) {
        CreateSlotRequest r = new CreateSlotRequest();
        r.setResourceId(9L);
        r.setStartTime(start);
        r.setEndTime(end);
        r.setCapacity(10);
        r.setAvailableCapacity(10);
        return r;
    }

    @Test
    void endBeforeStartIsRejected() {
        LocalDateTime start = LocalDateTime.now().plusHours(2);
        LocalDateTime end = LocalDateTime.now().plusHours(1);
        assertThrows(IllegalArgumentException.class,
                () -> service.createSlot(req(start, end)));
        verify(slotRepo, never()).save(any(AvailabilitySlot.class));
    }

    @Test
    void endAfterStartIsAccepted() {
        LocalDateTime start = LocalDateTime.now().plusHours(1);
        LocalDateTime end = LocalDateTime.now().plusHours(2);
        SlotResponse response = service.createSlot(req(start, end));
        assertNotNull(response);
        verify(slotRepo, times(1)).save(any(AvailabilitySlot.class));
    }
}
