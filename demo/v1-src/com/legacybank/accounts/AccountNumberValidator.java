package com.legacybank.accounts;

import java.math.BigInteger;

/** IBAN-style account number check (ISO 13616 mod-97). */
public class AccountNumberValidator {
    private static final BigInteger NINETY_SEVEN = BigInteger.valueOf(97);

    public boolean isValid(String accountNumber) {
        if (accountNumber == null) {
            return false;
        }
        String compact = accountNumber.replace(" ", "").toUpperCase();
        if (compact.length() < 15 || compact.length() > 34 || !compact.matches("[A-Z]{2}[0-9]{2}[A-Z0-9]+")) {
            return false;
        }
        String rearranged = compact.substring(4) + compact.substring(0, 4);
        StringBuilder digits = new StringBuilder();
        for (char c : rearranged.toCharArray()) {
            digits.append(Character.isDigit(c) ? String.valueOf(c) : String.valueOf(c - 'A' + 10));
        }
        return new BigInteger(digits.toString()).mod(NINETY_SEVEN).intValue() == 1;
    }
}
