package com.legacybank.ops;

/** Back-off between retries of the core-banking gateway. */
public final class RetryPolicy {
    private static final long BASE_DELAY_MS = 200L;
    private static final long MAX_DELAY_MS = 30_000L;

    private RetryPolicy() {}

    public static long delayMillis(int attempt) {
        if (attempt <= 0) {
            return 0L;
        }
        long delay = BASE_DELAY_MS << Math.min(attempt - 1, 20);
        return Math.min(delay, MAX_DELAY_MS);
    }
}
