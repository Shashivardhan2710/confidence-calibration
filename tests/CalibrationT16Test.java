package com.resourcebooking.booking.service;

import com.resourcebooking.booking.dto.BookingResponse;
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
 * Calibration task T16 (medium): if the slot capacity cannot be restored
 * when a booking is cancelled, the cancellation must fail. Passes on the
 * correct code, fails on the seeded bug (failed restore ignored).
 */
class CalibrationT16Test {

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

    @Test
    void failedCapacityRestoreFailsCancellation() {
        when(bookingRepo.findByIdForUpdate(42L))
                .thenReturn(Optional.of(booking(42L, BookingStatus.CONFIRMED, 3)));
        when(slotRepo.restoreCapacity(5L, 3)).thenReturn(0);
        when(bookingRepo.save(any(Booking.class)))
                .thenAnswer(inv -> inv.getArgument(0));

        assertThrows(IllegalStateException.class,
                () -> service.cancelBooking(42L));
        verify(bookingRepo, never()).save(any(Booking.class));
    }

    @Test
    void successfulCapacityRestoreCancels() {
        when(bookingRepo.findByIdForUpdate(42L))
                .thenReturn(Optional.of(booking(42L, BookingStatus.CONFIRMED, 3)));
        when(slotRepo.restoreCapacity(5L, 3)).thenReturn(1);
        when(slotRepo.findResourceIdBySlotId(5L)).thenReturn(7L);
        when(bookingRepo.save(any(Booking.class)))
                .thenAnswer(inv -> inv.getArgument(0));

        BookingResponse response = service.cancelBooking(42L);
        assertEquals(BookingStatus.CANCELLED, response.status());
    }
}
