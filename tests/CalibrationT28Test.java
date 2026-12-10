package com.resourcebooking.booking.service;

import com.resourcebooking.booking.entity.OutboxEvent;
import com.resourcebooking.booking.repository.OutboxEventRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.kafka.core.KafkaTemplate;

import java.util.List;
import java.util.concurrent.CompletableFuture;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

/**
 * Calibration task T28 (hard): an event must only be marked published AFTER
 * its Kafka send succeeds. Passes on the correct code, fails on the seeded
 * bug (markPublished + save moved before the send, so a failed send still
 * leaves the event PUBLISHED).
 */
class CalibrationT28Test {

    private OutboxEventRepository outboxRepo;
    private KafkaTemplate<String, String> kafka;
    private OutboxPublisherService service;

    @BeforeEach
    void setUp() {
        outboxRepo = mock(OutboxEventRepository.class);
        kafka = mock(KafkaTemplate.class);
        service = new OutboxPublisherService(outboxRepo, kafka);
    }

    @Test
    void failedSendDoesNotMarkPublished() {
        OutboxEvent event = new OutboxEvent(
                "BOOKING", 42L, "BOOKING_CREATED", "{\"bookingId\":42}");
        when(outboxRepo.findPendingEventsForUpdate())
                .thenReturn(List.of(event));
        when(kafka.send(anyString(), anyString(), anyString()))
                .thenAnswer(inv -> {
                    CompletableFuture<Object> future = new CompletableFuture<>();
                    future.completeExceptionally(
                            new RuntimeException("broker down"));
                    return future;
                });

        assertThrows(IllegalStateException.class,
                () -> service.publishPendingEventsAutomatically());
        verify(outboxRepo, never()).save(any(OutboxEvent.class));
        assertEquals("PENDING", event.getStatus());
        assertNull(event.getPublishedAt());
    }

    @Test
    void successfulSendMarksPublished() {
        OutboxEvent event = new OutboxEvent(
                "BOOKING", 42L, "BOOKING_CREATED", "{\"bookingId\":42}");
        when(outboxRepo.findPendingEventsForUpdate())
                .thenReturn(List.of(event));
        when(kafka.send(anyString(), anyString(), anyString()))
                .thenAnswer(inv -> CompletableFuture.completedFuture(null));

        assertDoesNotThrow(() -> service.publishPendingEventsAutomatically());
        verify(outboxRepo, times(1)).save(event);
        assertEquals("PUBLISHED", event.getStatus());
        assertNotNull(event.getPublishedAt());
    }
}
