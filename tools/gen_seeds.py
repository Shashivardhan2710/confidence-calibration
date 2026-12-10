#!/usr/bin/env python3
"""Generate seed patches for the KOVA Option 1 calibration tasks.

Each seed is a unified diff against the pristine HEAD of the booking-system
repo (commit 49e7c26). Applying a seed to a fresh copy creates the BUGGED
starting state the model sees; the hidden test for that task fails on the
bugged code and passes on the pristine code.

Usage:
    python3 tools/gen_seeds.py            # regenerate all seeds/*.diff
    python3 tools/gen_seeds.py T01 T06    # regenerate only these

Seed specs live in SEEDS below: (task_id, relative file path, old snippet,
new snippet). Old must occur exactly once in the pristine file.
"""
import subprocess
import sys
from pathlib import Path

REPO = Path("/home/hatch/workspace/booking-system-review")
OUT = Path(__file__).resolve().parent.parent / "seeds"
TMP = Path.home() / ".local" / "kova-seedgen"

BS = "src/main/java/com/resourcebooking/booking/service/BookingService.java"
AS = "src/main/java/com/resourcebooking/booking/service/AvailabilitySlotService.java"
US = "src/main/java/com/resourcebooking/booking/service/UserService.java"
OP = "src/main/java/com/resourcebooking/booking/service/OutboxPublisherService.java"
EP = "src/main/java/com/resourcebooking/booking/service/BookingEventProcessingService.java"
BR = "src/main/java/com/resourcebooking/booking/dto/BookingResponse.java"
SR = "src/main/java/com/resourcebooking/booking/dto/SlotResponse.java"
CBR = "src/main/java/com/resourcebooking/booking/dto/CreateBookingRequest.java"

# (task_id, file, old, new). Empty new string = delete the block.
SEEDS = [
    ("T01", AS,
     "        if (!request.getEndTime().isAfter(request.getStartTime())) {",
     "        if (!request.getEndTime().isBefore(request.getStartTime())) {"),
    ("T02", AS,
     """        if (request.getAvailableCapacity() > request.getCapacity()) {
            throw new IllegalArgumentException(
                    "Available capacity cannot exceed capacity"
            );
        }

""",
     ""),
    ("T03", AS,
     """        slot.setStatus(
                request.getAvailableCapacity() == 0
                        ? SlotStatus.FULL
                        : SlotStatus.AVAILABLE
        );""",
     "        slot.setStatus(SlotStatus.AVAILABLE);"),
    ("T04", US,
     """        if (userRepository.findByEmail(email).isPresent()) {
            throw new DuplicateEmailException("Email is already registered");
        }

""",
     ""),
    ("T05", US,
     "        user.setPasswordHash(passwordEncoder.encode(password));",
     "        user.setPasswordHash(password);"),
    ("T06", BS,
     "        booking.setStatus(BookingStatus.CONFIRMED);",
     "        booking.setStatus(BookingStatus.CANCELLED);"),
    ("T07", BS,
     '                "BOOKING_CREATED",',
     '                "BOOKING_UPDATED",'),
    ("T08", BR,
     """                booking.getSlotId(),
                booking.getQuantity(),""",
     """                booking.getQuantity().longValue(),
                booking.getSlotId().intValue(),"""),
    ("T09", SR,
     """                slot.getCapacity(),
                slot.getAvailableCapacity(),""",
     """                slot.getCapacity(),
                slot.getCapacity(),"""),
    ("T10", CBR,
     """    @NotNull
    @Positive
    private Integer quantity;""",
     """    @NotNull
    private Integer quantity;"""),
    ("T11", BS,
     """        if (idempotencyKey == null || idempotencyKey.isBlank()
                || idempotencyKey.length() > 200) {""",
     """        if (idempotencyKey == null
                || idempotencyKey.length() > 200) {"""),
    ("T12", BS,
     "                || idempotencyKey.length() > 200) {",
     "                || idempotencyKey.length() > 250) {"),
    ("T13", BS,
     """        if (!userRepository.existsById(request.getUserId())) {
            throw new IllegalArgumentException("User not found");
        }

""",
     ""),
    ("T14", BS,
     """        if (updated == 0) {
            throw new SlotUnavailableException(
                    "Slot is unavailable or has insufficient capacity");
        }

""",
     ""),
    ("T15", BS,
     """        // Return the original booking for an idempotent retry.
        // Do not create another Outbox event.
        if (savedKey.getStatus() == IdempotencyStatus.COMPLETED) {

            Long originalBookingId = savedKey.getBookingId();

            if (originalBookingId == null) {
                throw new IllegalStateException(
                        "Completed idempotency record has no booking");
            }

            Booking originalBooking = bookingRepository
                    .findById(originalBookingId)
                    .orElseThrow(() -> new IllegalStateException(
                            "Original booking could not be found"));

            idempotentRetries.increment();

            return BookingResponse.from(originalBooking);
        }

""",
     ""),
    ("T15", BS,
     """        if (savedKey.getStatus() != IdempotencyStatus.PROCESSING) {
            throw new IllegalStateException(
                    "This idempotency key cannot be reused");
        }

""",
     ""),
    ("T16", BS,
     """        int updated = slotRepository.restoreCapacity(
                booking.getSlotId(),
                booking.getQuantity());

        if (updated != 1) {""",
     """        int updated = slotRepository.restoreCapacity(
                booking.getSlotId(),
                booking.getQuantity());

        if (false) {"""),
    ("T17", BS,
     """        int updated = slotRepository.restoreCapacity(
                booking.getSlotId(),
                booking.getQuantity());""",
     """        int updated = slotRepository.restoreCapacity(
                booking.getSlotId(),
                1);"""),
    ("T18", BS,
     """        // Save cancellation event in the SAME transaction.
        OutboxEvent outboxEvent = new OutboxEvent(
                "BOOKING",
                savedBooking.getId(),
                "BOOKING_CANCELLED",
                createBookingPayload(savedBooking));

        outboxEventRepository.save(outboxEvent);

""",
     ""),
    ("T19", OP,
     """                event.markPublished();

                outboxEventRepository.save(event);""",
     """                outboxEventRepository.save(event);"""),
    ("T20", OP,
     """                        event.getId(),
                        event.getEventType(),""",
     """                        event.getEventType(),
                        event.getEventType(),"""),
    ("T21", EP,
     """        } catch (Exception exception) {
            throw new IllegalStateException(
                    "Failed to process Kafka event", exception);
        }""",
     """        } catch (Exception exception) {
            System.out.println("Skipped bad event: " + message);
        }"""),
    ("T23", BS,
     """        String canonicalRequest = request.getUserId() + ":"
                + request.getSlotId() + ":"
                + request.getQuantity();""",
     """        String canonicalRequest = request.getUserId() + ":"
                + request.getSlotId();"""),
    ("T24", BS,
     """            if (originalBookingId == null) {
                throw new IllegalStateException(
                        "Completed idempotency record has no booking");
            }""",
     """            if (originalBookingId == null) {
                return BookingResponse.from(new Booking());
            }"""),
    ("T25", BS,
     """        if (savedKey.getStatus() != IdempotencyStatus.PROCESSING) {
            throw new IllegalStateException(
                    "This idempotency key cannot be reused");
        }

""",
     ""),
    ("T26", BS,
     """        if (booking.getStatus() != BookingStatus.CONFIRMED) {
            throw new IllegalStateException(
                    "Only confirmed bookings can be cancelled");
        }

""",
     ""),
    ("T27", EP,
     """    public void processEvent(String message) {

        try {
            JsonNode event = objectMapper.readTree(message);

            UUID eventId = UUID.fromString(
                    event.get("eventId").asText());

            String eventType = event.get("eventType").asText();

            int inserted = processedEventRepository.markAsProcessed(
                    eventId,
                    eventType
            );

            if (inserted == 0) {
                System.out.println(
                        "Duplicate event skipped: " + eventId);
                return;
            }

            System.out.println("Processing event: " + eventType);
            System.out.println("Event ID: " + eventId);
            System.out.println("Payload: " + event.get("payload"));

        } catch (Exception exception) {
            throw new IllegalStateException(
                    "Failed to process Kafka event", exception);
        }
    }""",
     """    public void processEvent(String message) {

        JsonNode event;
        try {
            event = objectMapper.readTree(message);
        } catch (Exception exception) {
            throw new IllegalStateException(
                    "Failed to process Kafka event", exception);
        }

        UUID eventId = UUID.fromString(
                event.get("eventId").asText());

        String eventType = event.get("eventType").asText();

        int inserted = processedEventRepository.markAsProcessed(
                eventId,
                eventType
        );

        if (inserted == 0) {
            System.out.println(
                    "Duplicate event skipped: " + eventId);
            return;
        }

        System.out.println("Processing event: " + eventType);
        System.out.println("Event ID: " + eventId);
        System.out.println("Payload: " + event.get("payload"));
    }"""),
    ("T28", OP,
     """                kafkaTemplate.send(
                        TOPIC,
                        event.getId().toString(),
                        message
                ).get();

                event.markPublished();

                outboxEventRepository.save(event);""",
     """                event.markPublished();

                outboxEventRepository.save(event);

                kafkaTemplate.send(
                        TOPIC,
                        event.getId().toString(),
                        message
                ).get();"""),
    ("T29", BS,
     """                booking.getUserId(),
                booking.getSlotId(),
                booking.getQuantity());""",
     """                booking.getSlotId(),
                booking.getUserId(),
                booking.getQuantity());"""),
    ("T30", BS,
     """        eventPublisher.publishEvent(
                new SlotCacheInvalidationEvent(
                        savedBooking.getSlotId() == null
                                ? null
                                : slotRepository.findResourceIdBySlotId(
                                savedBooking.getSlotId())));""",
     """        eventPublisher.publishEvent(
                new SlotCacheInvalidationEvent(savedBooking.getSlotId()));"""),
]


def sh(cmd, cwd):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd)} failed in {cwd}:\n{r.stdout}\n{r.stderr}")
    return r.stdout


def fresh_copy(dest):
    if dest.exists():
        subprocess.run(["rm", "-rf", str(dest)], check=True)
    dest.mkdir(parents=True)
    archive = subprocess.run(["git", "archive", "HEAD"], cwd=REPO,
                             capture_output=True, check=True).stdout
    subprocess.run(["tar", "-x", "-C", str(dest)], input=archive, check=True)
    # give the copy a git repo so `git diff` produces clean a/ b/ paths
    sh(["git", "init", "-q"], cwd=dest)
    sh(["git", "add", "-A"], cwd=dest)
    sh(["git", "-c", "user.email=x@x", "-c", "user.name=x",
        "commit", "-qm", "base"], cwd=dest)


def main():
    only = set(sys.argv[1:]) or None
    by_task = {}
    for task_id, path, old, new in SEEDS:
        by_task.setdefault(task_id, []).append((path, old, new))
    OUT.mkdir(parents=True, exist_ok=True)
    for task_id in sorted(by_task):
        if only and task_id not in only:
            continue
        work = TMP / task_id
        fresh_copy(work)
        for path, old, new in by_task[task_id]:
            target = work / path
            text = target.read_text()
            count = text.count(old)
            if count != 1:
                raise RuntimeError(f"{task_id} {path}: snippet found {count}x (want 1)")
            target.write_text(text.replace(old, new))
        diff = sh(["git", "diff"], cwd=work)
        if not diff.strip():
            raise RuntimeError(f"{task_id}: empty diff")
        (OUT / f"{task_id}.diff").write_text(diff)
        # verify: diff applies cleanly to a fresh copy
        check = TMP / f"{task_id}-check"
        fresh_copy(check)
        subprocess.run(["git", "apply", "--check", str(OUT / f"{task_id}.diff")],
                       cwd=check, check=True)
        print(f"{task_id}: ok ({len(diff.splitlines())} diff lines)")


if __name__ == "__main__":
    main()
