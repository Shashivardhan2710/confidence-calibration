package com.resourcebooking.booking.service;

import com.resourcebooking.booking.dto.CreateBookingRequest;
import com.resourcebooking.booking.entity.Booking;
import com.resourcebooking.booking.entity.IdempotencyKey;
import com.resourcebooking.booking.entity.IdempotencyStatus;
import com.resourcebooking.booking.exception.SlotUnavailableException;
import com.resourcebooking.booking.repository.AvailabilitySlotRepository;
import com.resourcebooking.booking.repository.BookingRepository;
import com.resourcebooking.booking.repository.IdempotencyKeyRepository;
import com.resourcebooking.booking.repository.OutboxEventRepository;
import com.resourcebooking.booking.repository.UserRepository;
import io.micrometer.core.instrument.simple.SimpleMeterRegistry;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.context.ApplicationEventPublisher;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.HexFormat;
import java.util.Optional;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

/**
 * Calibration task T14 (medium): a booking must fail when the capacity
 * reservation reports that nothing was reserved. Passes on the correct
 * code, fails on the seeded bug (reserveCapacity == 0 check removed).
 */
class CalibrationT14Test {

    private AvailabilitySlotRepository slotRepo;
    private BookingRepository bookingRepo;
    private UserRepository userRepo;
    private IdempotencyKeyRepository idemRepo;
    private OutboxEventRepository outboxRepo;
    private ApplicationEventPublisher publisher;
    private BookingService service;

    @BeforeEach
    void setUp() {
        slotRepo = mock(AvailabilitySlotRepository.class);
        bookingRepo = mock(BookingRepository.class);
        userRepo = mock(UserRepository.class);
        idemRepo = mock(IdempotencyKeyRepository.class);
        outboxRepo = mock(OutboxEventRepository.class);
        publisher = mock(ApplicationEventPublisher.class);
        service = new BookingService(slotRepo, bookingRepo, userRepo,
                idemRepo, outboxRepo, publisher, new SimpleMeterRegistry());
    }

    static String sha256(String s) {
        try {
            return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256")
                    .digest(s.getBytes(StandardCharsets.UTF_8)));
        } catch (Exception e) {
            throw new RuntimeException(e);
        }
    }

    static CreateBookingRequest req(long user, long slot, int qty) {
        CreateBookingRequest r = new CreateBookingRequest();
        r.setUserId(user);
        r.setSlotId(slot);
        r.setQuantity(qty);
        return r;
    }

    void stubUpToReserve(int reserveResult) {
        when(userRepo.existsById(1L)).thenReturn(true);
        IdempotencyKey key = new IdempotencyKey();
        key.setUserId(1L);
        key.setKey("key-1");
        key.setRequestHash(sha256("1:5:3"));
        key.setStatus(IdempotencyStatus.PROCESSING);
        when(idemRepo.findByUserIdAndKeyForUpdate(1L, "key-1"))
                .thenReturn(Optional.of(key));
        when(slotRepo.reserveCapacity(5L, 3)).thenReturn(reserveResult);
        when(slotRepo.findResourceIdBySlotId(5L)).thenReturn(7L);
        when(bookingRepo.save(any(Booking.class)))
                .thenAnswer(inv -> inv.getArgument(0));
    }

    @Test
    void zeroReservedCapacityFails() {
        stubUpToReserve(0);
        assertThrows(SlotUnavailableException.class,
                () -> service.createBooking(req(1, 5, 3), "key-1"));
        verify(bookingRepo, never()).save(any(Booking.class));
    }

    @Test
    void reservedCapacitySucceeds() {
        stubUpToReserve(1);
        assertNotNull(service.createBooking(req(1, 5, 3), "key-1"));
        verify(bookingRepo, times(1)).save(any(Booking.class));
    }
}
