package com.resourcebooking.booking.service;

import com.resourcebooking.booking.entity.User;
import com.resourcebooking.booking.entity.UserStatus;
import com.resourcebooking.booking.exception.DuplicateEmailException;
import com.resourcebooking.booking.repository.UserRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;

import java.util.Optional;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

/**
 * Calibration task T04 (easy): registering with an already-used email must
 * be rejected. Passes on the correct code, fails on the seeded bug
 * (duplicate-email check removed).
 */
class CalibrationT04Test {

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
    void duplicateEmailIsRejected() {
        when(userRepo.findByEmail("taken@example.com"))
                .thenReturn(Optional.of(new User()));
        assertThrows(DuplicateEmailException.class,
                () -> service.createUser(
                        "Someone", "taken@example.com", "Secret123!"));
        verify(userRepo, never()).save(any(User.class));
    }

    @Test
    void newEmailIsAccepted() {
        when(userRepo.findByEmail("new@example.com"))
                .thenReturn(Optional.empty());
        User user = service.createUser(
                "Someone", "new@example.com", "Secret123!");
        assertEquals(UserStatus.ACTIVE, user.getStatus());
        verify(userRepo, times(1)).save(any(User.class));
    }
}
