package com.resourcebooking.booking.service;

import com.resourcebooking.booking.entity.User;
import com.resourcebooking.booking.entity.UserStatus;
import com.resourcebooking.booking.repository.UserRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;

import java.util.Optional;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

/**
 * Calibration task T05 (easy): passwords must be hashed before storage.
 * Passes on the correct code, fails on the seeded bug (raw password stored).
 */
class CalibrationT05Test {

    private UserRepository userRepo;
    private UserService service;

    @BeforeEach
    void setUp() {
        userRepo = mock(UserRepository.class);
        service = new UserService(userRepo, new BCryptPasswordEncoder());
        when(userRepo.save(any(User.class)))
                .thenAnswer(inv -> inv.getArgument(0));
    }

    @Test
    void passwordIsHashedBeforeSaving() {
        when(userRepo.findByEmail("new@example.com"))
                .thenReturn(Optional.empty());
        User user = service.createUser(
                "Someone", "new@example.com", "Secret123!");
        assertNotNull(user.getPasswordHash());
        assertNotEquals("Secret123!", user.getPasswordHash());
        assertTrue(new BCryptPasswordEncoder()
                .matches("Secret123!", user.getPasswordHash()));
        assertEquals(UserStatus.ACTIVE, user.getStatus());
    }
}
