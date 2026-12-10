package com.resourcebooking.booking.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.resourcebooking.booking.repository.ProcessedEventRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

/**
 * Calibration task T27 (hard): an event missing the eventId field must
 * fail with a wrapped IllegalStateException, not a raw NullPointerException.
 * Passes on the correct code, fails on the seeded bug (try/catch narrowed
 * to the JSON parse only, so the null dereference escapes unwrapped).
 */
class CalibrationT27Test {

    private ProcessedEventRepository processedRepo;
    private BookingEventProcessingService service;

    @BeforeEach
    void setUp() {
        processedRepo = mock(ProcessedEventRepository.class);
        service = new BookingEventProcessingService(processedRepo, new ObjectMapper());
    }

    @Test
    void missingEventIdIsAWrappedError() {
        String message = "{\"eventType\":\"BOOKING_CREATED\","
                + "\"payload\":{\"bookingId\":42}}";
        IllegalStateException thrown = assertThrows(
                IllegalStateException.class,
                () -> service.processEvent(message));
        assertEquals("Failed to process Kafka event", thrown.getMessage());
        assertNotNull(thrown.getCause());
    }

    @Test
    void validEventIsProcessed() {
        UUID id = UUID.randomUUID();
        when(processedRepo.markAsProcessed(eq(id), eq("BOOKING_CREATED")))
                .thenReturn(1);
        String message = "{\"eventId\":\"" + id
                + "\",\"eventType\":\"BOOKING_CREATED\","
                + "\"payload\":{\"bookingId\":42}}";
        assertDoesNotThrow(() -> service.processEvent(message));
        verify(processedRepo).markAsProcessed(id, "BOOKING_CREATED");
    }
}
