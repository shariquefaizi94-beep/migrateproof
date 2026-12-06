package com.legacybank.billing;

import java.math.BigDecimal;
import java.math.MathContext;
import java.math.RoundingMode;

/** Simple monthly interest. Upgraded to Java 21: clearer arithmetic. */
public final class InterestCalculator {
    private static final BigDecimal TWELVE = BigDecimal.valueOf(12);
    private static final BigDecimal HUNDRED = BigDecimal.valueOf(100);

    private InterestCalculator() {}

    public static BigDecimal monthlyInterest(BigDecimal principal, BigDecimal annualRatePercent) {
        if (principal.signum() < 0 || annualRatePercent.signum() < 0) {
            throw new IllegalArgumentException("principal and rate must not be negative");
        }
        var monthlyRate = annualRatePercent.divide(HUNDRED, MathContext.DECIMAL64).divide(TWELVE, MathContext.DECIMAL64);
        return principal.multiply(monthlyRate).setScale(2, RoundingMode.HALF_UP);
    }
}
