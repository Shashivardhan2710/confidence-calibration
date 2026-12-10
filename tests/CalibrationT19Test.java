package com.resourcebooking.booking.service;

import com.resourcebooking.booking.entity.OutboxEvent;
import com.resourcebooking.booking.repository.OutboxEventRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.kafka.core.KafkaTemplate;

import java.util.List;
import java.util.concurrent.CompletableFuture;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

/**
 * Calibration task T19 (medium): a successfully published outbox event
 * must be marked PUBLISHED with a timestamp. Passes on the correct code,
 * fails on the seeded bug (markPublished call removed).
 */
class CalibrationT19Test {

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
    void publishedEventIsMarkedPublished() {
        OutboxEvent event = new OutboxEvent(
                "BOOKING", 42L, "BOOKING_CREATED", "{\"bookingId\":42}");
        when(outboxRepo.findPendingEventsForUpdate())
                .thenReturn(List.of(event));
        when(kafka.send(anyString(), anyString(), anyString()))
                .thenAnswer(inv -> CompletableFuture.completedFuture(null));

        service.publishPendingEventsAutomatically();

        ArgumentCaptor<OutboxEvent> captor =
                ArgumentCaptor.forClass(OutboxEvent.class);
        verify(outboxRepo, times(1)).save(captor.capture());
        assertEquals("PUBLISHED", captor.getValue().getStatus());
        assertNotNull(captor.getValue().getPublishedAt());
    }
}
