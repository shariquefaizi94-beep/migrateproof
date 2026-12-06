package com.legacybank.calendar;

import java.time.DayOfWeek;
import java.time.LocalDate;
import java.util.EnumSet;

/** Working days between two dates. Upgraded to Java 21 streams. */
public final class BusinessDays {
    private static final EnumSet<DayOfWeek> WEEKEND = EnumSet.of(DayOfWeek.SATURDAY, DayOfWeek.SUNDAY);

    private BusinessDays() {}

    public static int between(LocalDate from, LocalDate to) {
        if (to.isBefore(from)) {
            throw new IllegalArgumentException("'to' is before 'from'");
        }
        return (int) from.datesUntil(to.plusDays(1))
                .filter(d -> !WEEKEND.contains(d.getDayOfWeek()))
                .count();
    }
}
