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
 * Calibration task T17 (medium): cancelling a booking must restore exactly
 * the booked quantity to the slot. Passes on the correct code, fails on
 * the seeded bug (only 1 unit restored).
 */
class CalibrationT17Test {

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

    @Test
    void cancelRestoresFullQuantity() {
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

        BookingResponse response = service.cancelBooking(42L);

        assertEquals(BookingStatus.CANCELLED, response.status());
        verify(slotRepo, times(1)).restoreCapacity(5L, 3);
    }
}
