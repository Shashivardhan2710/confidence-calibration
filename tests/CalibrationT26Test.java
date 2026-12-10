package com.resourcebooking.booking.service;

import com.resourcebooking.booking.entity.Booking;
import com.resourcebooking.booking.entity.BookingStatus;
import com.resourcebooking.booking.repository.AvailabilitySlotRepository;
import com.resourcebooking.booking.repository.BookingRepository;
import com.resourcebooking.booking.repository.IdempotencyKeyRepository;
import com.resourcebooking.booking.repository.OutboxEventRepository;
import com.resourcebooking.booking.repository.UserRepository;
import io.micrometer.core.instrument.simple.SimpleMeterRegistry;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.context.ApplicationEventPublisher;

import java.lang.reflect.Field;
import java.util.Optional;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

/**
 * Calibration task T26 (hard): only CONFIRMED bookings may be cancelled.
 * Passes on the correct code, fails on the seeded bug (CONFIRMED-only
 * guard removed).
 */
class CalibrationT26Test {

    private AvailabilitySlotRepository slotRepo;
    private BookingRepository bookingRepo;
    private BookingService service;

    @BeforeEach
    void setUp() {
        slotRepo = mock(AvailabilitySlotRepository.class);
        bookingRepo = mock(BookingRepository.class);
        UserRepository userRepo = mock(UserRepository.class);
        IdempotencyKeyRepository idemRepo = mock(IdempotencyKeyRepository.class);
        OutboxEventRepository outboxRepo = mock(OutboxEventRepository.class);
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

    static Booking booking(long id, BookingStatus status, int qty) {
        Booking b = new Booking();
        setId(b, id);
        b.setSlotId(5L);
        b.setQuantity(qty);
        b.setStatus(status);
        b.setBookingReference("ref-1");
        b.setUserId(1L);
        return b;
    }

    void stubCancelPath(BookingStatus status) {
        when(bookingRepo.findByIdForUpdate(42L))
                .thenReturn(Optional.of(booking(42L, status, 3)));
        when(slotRepo.restoreCapacity(5L, 3)).thenReturn(1);
        when(slotRepo.findResourceIdBySlotId(5L)).thenReturn(7L);
        when(bookingRepo.save(any(Booking.class)))
                .thenAnswer(inv -> inv.getArgument(0));
    }

    @Test
    void pendingBookingCannotBeCancelled() {
        stubCancelPath(BookingStatus.PENDING);
        assertThrows(IllegalStateException.class,
                () -> service.cancelBooking(42L));
        verify(slotRepo, never()).restoreCapacity(anyLong(), anyInt());
    }

    @Test
    void expiredBookingCannotBeCancelled() {
        stubCancelPath(BookingStatus.EXPIRED);
        assertThrows(IllegalStateException.class,
                () -> service.cancelBooking(42L));
        verify(slotRepo, never()).restoreCapacity(anyLong(), anyInt());
    }

    @Test
    void confirmedBookingCanBeCancelled() {
        stubCancelPath(BookingStatus.CONFIRMED);
        assertNotNull(service.cancelBooking(42L));
        verify(slotRepo, times(1)).restoreCapacity(5L, 3);
    }
}
