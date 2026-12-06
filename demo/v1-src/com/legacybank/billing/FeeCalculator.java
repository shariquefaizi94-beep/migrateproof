package com.legacybank.billing;

/** Monthly account maintenance fees, in cents. */
public final class FeeCalculator {
    private static final long LOW_BALANCE_LIMIT = 100_000L;   // 1,000.00
    private static final long MID_BALANCE_LIMIT = 500_000L;   // 5,000.00

    private FeeCalculator() {}

    public static long monthlyFee(long balanceCents) {
        if (balanceCents < 0) {
            throw new IllegalArgumentException("balance must not be negative");
        }
        if (balanceCents < LOW_BALANCE_LIMIT) {
            return 2_500L;
        }
        if (balanceCents < MID_BALANCE_LIMIT) {
            return 1_000L;
        }
        return 0L;
    }
}
