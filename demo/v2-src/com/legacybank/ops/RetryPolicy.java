package com.legacybank.ops;

import java.time.Duration;

/** Back-off between retries of the core-banking gateway. Upgraded to java.time. */
public final class RetryPolicy {
    private static final Duration BASE_DELAY = Duration.ofMillis(200);
    private static final Duration MAX_DELAY = Duration.ofSeconds(30);

    private RetryPolicy() {}

    public static long delayMillis(int attempt) {
        if (attempt <= 0) {
            return 0L;
        }
        var delay = BASE_DELAY.multipliedBy(1L << Math.min(attempt - 1, 20));
        return (delay.compareTo(MAX_DELAY) > 0 ? MAX_DELAY : delay).toMillis();
    }
}
