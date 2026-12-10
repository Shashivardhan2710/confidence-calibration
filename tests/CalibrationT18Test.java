package com.resourcebooking.booking.service;

import com.resourcebooking.booking.entity.Booking;
import com.resourcebooking.booking.entity.BookingStatus;
import com.resourcebooking.booking.entity.OutboxEvent;
import com.resourcebooking.booking.repository.AvailabilitySlotRepository;
import com.resourcebooking.booking.repository.BookingRepository;
import com.resourcebooking.booking.repository.IdempotencyKeyRepository;
import com.resourcebooking.booking.repository.OutboxEventRepository;
import com.resourcebooking.booking.repository.UserRepository;
import io.micrometer.core.instrument.simple.SimpleMeterRegistry;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.context.ApplicationEventPublisher;

import java.lang.reflect.Field;
import java.util.Optional;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

/**
 * Calibration task T18 (medium): cancelling a booking must write a
 * BOOKING_CANCELLED event to the outbox. Passes on the correct code, fails
 * on the seeded bug (cancellation event removed).
 */
class CalibrationT18Test {

    private AvailabilitySlotRepository slotRepo;
    private BookingRepository bookingRepo;
    private OutboxEventRepository outboxRepo;
    private BookingService service;

    @BeforeEach
    void setUp() {
        slotRepo = mock(AvailabilitySlotRepository.class);
        bookingRepo = mock(BookingRepository.class);
        UserRepository userRepo = mock(UserRepository.class);
        IdempotencyKeyRepository idemRepo = mock(IdempotencyKeyRepository.class);
        outboxRepo = mock(OutboxEventRepository.class);
        ApplicationEventPublisher publisher = mock(ApplicationEventPublisher.class);
        service = new BookingService(slotRepo, bookingRepo, userRepo,
                idemRepo, outboxRepo, publisher, new SimpleMeterRegistry());
    }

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
    void cancelWritesCancellationEvent() {
        Booking b = new Booking();
        setId(b, 42L);
        b.setSlotId(5L);
        b.setQuantity(3);
        b.setStatus(BookingStatus.CONFIRMED);
        b.setBookingReference("ref-1");
        b.setUserId(1L);
        when(bookingRepo.findByIdForUpdate(42L)).thenReturn(Optional.of(b));
        when(slotRepo.restoreCapacity(5L, 3)).thenReturn(1);
        when(slotRepo.findResourceIdBySlotId(5L)).thenReturn(7L);
        when(bookingRepo.save(any(Booking.class)))
                .thenAnswer(inv -> inv.getArgument(0));

        service.cancelBooking(42L);

        ArgumentCaptor<OutboxEvent> captor =
                ArgumentCaptor.forClass(OutboxEvent.class);
        verify(outboxRepo, times(1)).save(captor.capture());
        assertEquals("BOOKING_CANCELLED", captor.getValue().getEventType());
        assertEquals("BOOKING", captor.getValue().getAggregateType());
        assertEquals(42L, captor.getValue().getAggregateId());
    }
}
