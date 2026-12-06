package com.legacybank.accounts;

import java.math.BigInteger;
import java.util.Locale;
import java.util.regex.Pattern;

/** IBAN-style account number check (ISO 13616 mod-97). Upgraded to Java 21. */
public class AccountNumberValidator {
    private static final BigInteger NINETY_SEVEN = BigInteger.valueOf(97);
    private static final Pattern SHAPE = Pattern.compile("[A-Z]{2}[0-9]{2}[A-Z0-9]{11,30}");

    public boolean isValid(String accountNumber) {
        if (accountNumber == null || accountNumber.isBlank()) {
            return false;
        }
        var compact = accountNumber.strip().toUpperCase(Locale.ROOT);
        if (!SHAPE.matcher(compact).matches()) {
            return false;
        }
        var rearranged = compact.substring(4) + compact.substring(0, 4);
        var digits = new StringBuilder();
        rearranged.chars().forEach(c -> digits.append(Character.isDigit(c) ? Character.toString(c) : String.valueOf(c - 'A' + 10)));
        return new BigInteger(digits.toString()).mod(NINETY_SEVEN).intValue() == 1;
    }
}
