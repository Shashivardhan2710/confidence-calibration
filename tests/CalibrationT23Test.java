package com.resourcebooking.booking.service;

import com.resourcebooking.booking.dto.BookingResponse;
import com.resourcebooking.booking.dto.CreateBookingRequest;
import com.resourcebooking.booking.entity.Booking;
import com.resourcebooking.booking.entity.BookingStatus;
import com.resourcebooking.booking.entity.IdempotencyKey;
import com.resourcebooking.booking.entity.IdempotencyStatus;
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
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.HashMap;
import java.util.HexFormat;
import java.util.Map;
import java.util.Optional;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

/**
 * Calibration task T23 (hard): reusing an idempotency key with DIFFERENT
 * booking details (same user/slot, different quantity) must be rejected
 * with an error. Passes on the correct code, fails on the seeded bug (the
 * request fingerprint drops the quantity, so the changed request looks
 * identical). Uses an in-memory fake for the idempotency-key table.
 */
class CalibrationT23Test {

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
    void sameKeyWithDifferentQuantityIsRejected() {
        Map<String, IdempotencyKey> store = new HashMap<>();
        when(userRepo.existsById(1L)).thenReturn(true);
        when(idemRepo.insertIfAbsent(anyLong(), anyString(), anyString(), any()))
                .thenAnswer(inv -> {
                    String key = inv.getArgument(1);
                    String hash = inv.getArgument(2);
                    if (!store.containsKey(key)) {
                        IdempotencyKey nk = new IdempotencyKey();
                        nk.setUserId(1L);
                        nk.setKey(key);
                        nk.setRequestHash(hash);
                        nk.setStatus(IdempotencyStatus.PROCESSING);
                        store.put(key, nk);
                        return 1;
                    }
                    return 0;
                });
        when(idemRepo.findByUserIdAndKeyForUpdate(eq(1L), anyString()))
                .thenAnswer(inv -> Optional.ofNullable(
                        store.get(inv.getArgument(1))));
        when(slotRepo.reserveCapacity(eq(5L), anyInt())).thenReturn(1);
        when(slotRepo.findResourceIdBySlotId(5L)).thenReturn(7L);
        Booking saved = new Booking();
        setId(saved, 42L);
        saved.setBookingReference("ref-1");
        saved.setUserId(1L);
        saved.setSlotId(5L);
        saved.setQuantity(2);
        saved.setStatus(BookingStatus.CONFIRMED);
        when(bookingRepo.save(any(Booking.class))).thenAnswer(inv -> {
            Booking b = inv.getArgument(0);
            setId(b, 42L);
            return b;
        });
        when(bookingRepo.findById(42L)).thenReturn(Optional.of(saved));

        // First call: quantity 2, completes.
        BookingResponse first = service.createBooking(req(1, 5, 2), "key-1");
        assertEquals(42L, first.id());

        // Second call: same key, same user/slot, DIFFERENT quantity.
        assertThrows(IllegalStateException.class,
                () -> service.createBooking(req(1, 5, 5), "key-1"));
        // No second booking was created.
        verify(bookingRepo, times(1)).save(any(Booking.class));
    }
}
