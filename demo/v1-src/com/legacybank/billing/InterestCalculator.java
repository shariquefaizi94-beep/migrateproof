package com.legacybank.billing;

import java.math.BigDecimal;
import java.math.RoundingMode;

/** Simple monthly interest on a principal at an annual percentage rate. */
public final class InterestCalculator {
    private static final BigDecimal MONTHS_TIMES_PERCENT = new BigDecimal("1200");

    private InterestCalculator() {}

    public static BigDecimal monthlyInterest(BigDecimal principal, BigDecimal annualRatePercent) {
        if (principal.signum() < 0 || annualRatePercent.signum() < 0) {
            throw new IllegalArgumentException("principal and rate must not be negative");
        }
        return principal.multiply(annualRatePercent).divide(MONTHS_TIMES_PERCENT, 2, RoundingMode.HALF_EVEN);
    }
}
