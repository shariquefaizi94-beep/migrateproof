package com.legacybank.calendar;

import java.time.DayOfWeek;
import java.time.LocalDate;

/** Working days between two dates (weekends excluded, no holiday calendar). */
public final class BusinessDays {
    private BusinessDays() {}

    /** Counts Monday-to-Friday days from {@code from} (inclusive) to {@code to} (exclusive). */
    public static int between(LocalDate from, LocalDate to) {
        if (to.isBefore(from)) {
            throw new IllegalArgumentException("'to' is before 'from'");
        }
        int days = 0;
        for (LocalDate d = from; d.isBefore(to); d = d.plusDays(1)) {
            DayOfWeek w = d.getDayOfWeek();
            if (w != DayOfWeek.SATURDAY && w != DayOfWeek.SUNDAY) {
                days++;
            }
        }
        return days;
    }
}
