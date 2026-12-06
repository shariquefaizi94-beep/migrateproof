package com.legacybank.ops;

/** Sequential transaction reference numbers. */
public final class TransactionIds {
    private static long counter = 0L;

    private TransactionIds() {}

    public static synchronized String next() {
        counter++;
        return String.format("TX%06d", counter);
    }
}
