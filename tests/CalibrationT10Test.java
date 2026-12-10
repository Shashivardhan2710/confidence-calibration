package com.resourcebooking.booking.dto;

import jakarta.validation.Validation;
import jakarta.validation.Validator;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Calibration task T10 (easy): booking quantity must be positive.
 * Passes on the correct code, fails on the seeded bug (@Positive removed).
 */
class CalibrationT10Test {

    private final Validator validator =
            Validation.buildDefaultValidatorFactory().getValidator();

    private CreateBookingRequest req(int qty) {
        CreateBookingRequest r = new CreateBookingRequest();
        r.setUserId(1L);
        r.setSlotId(5L);
        r.setQuantity(qty);
        return r;
    }

    @Test
    void zeroQuantityIsRejected() {
        assertFalse(validator.validate(req(0)).isEmpty());
    }

    @Test
    void negativeQuantityIsRejected() {
        assertFalse(validator.validate(req(-2)).isEmpty());
    }

    @Test
    void positiveQuantityIsAccepted() {
        assertTrue(validator.validate(req(3)).isEmpty());
    }
}
