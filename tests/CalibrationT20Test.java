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
 * Calibration task T20 (medium): the Kafka message's eventId field must
 * hold the event's UUID. Passes on the correct code, fails on the seeded
 * bug (event type string used as the eventId).
 */
class CalibrationT20Test {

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
    void messageCarriesEventUuidAsEventId() {
        OutboxEvent event = new OutboxEvent(
                "BOOKING", 42L, "BOOKING_CREATED", "{\"bookingId\":42}");
        when(outboxRepo.findPendingEventsForUpdate())
                .thenReturn(List.of(event));
        when(kafka.send(anyString(), anyString(), anyString()))
                .thenAnswer(inv -> CompletableFuture.completedFuture(null));

        service.publishPendingEventsAutomatically();

        ArgumentCaptor<String> topicCaptor = ArgumentCaptor.forClass(String.class);
        ArgumentCaptor<String> keyCaptor = ArgumentCaptor.forClass(String.class);
        ArgumentCaptor<String> messageCaptor = ArgumentCaptor.forClass(String.class);
        verify(kafka, times(1)).send(
                topicCaptor.capture(), keyCaptor.capture(), messageCaptor.capture());
        assertEquals("booking-events", topicCaptor.getValue());
        assertEquals(event.getId().toString(), keyCaptor.getValue());
        String message = messageCaptor.getValue();
        assertTrue(message.contains(event.getId().toString()),
                "message must contain the event UUID as eventId, got: " + message);
        assertTrue(message.contains("\"eventType\":\"BOOKING_CREATED\""),
                "message must contain the event type, got: " + message);
    }
}
