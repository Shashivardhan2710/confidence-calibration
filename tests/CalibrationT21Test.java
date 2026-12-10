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
 * Calibration task T21 (medium): malformed Kafka messages must fail loudly
 * instead of being silently skipped. Passes on the correct code, fails on
 * the seeded bug (exception swallowed).
 */
class CalibrationT21Test {

    private ProcessedEventRepository processedRepo;
    private BookingEventProcessingService service;

    @BeforeEach
    void setUp() {
        processedRepo = mock(ProcessedEventRepository.class);
        service = new BookingEventProcessingService(processedRepo, new ObjectMapper());
    }

    @Test
    void malformedJsonRaisesError() {
        assertThrows(IllegalStateException.class,
                () -> service.processEvent("this is not json"));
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

    @Test
    void duplicateEventIsSkipped() {
        UUID id = UUID.randomUUID();
        when(processedRepo.markAsProcessed(eq(id), eq("BOOKING_CREATED")))
                .thenReturn(0);
        String message = "{\"eventId\":\"" + id
                + "\",\"eventType\":\"BOOKING_CREATED\","
                + "\"payload\":{\"bookingId\":42}}";
        assertDoesNotThrow(() -> service.processEvent(message));
    }
}
