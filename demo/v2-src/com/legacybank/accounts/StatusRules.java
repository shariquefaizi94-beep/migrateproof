package com.legacybank.accounts;

/** Account status rules. Upgraded to Java 21 switch expressions. */
public final class StatusRules {
    private StatusRules() {}

    public static AccountStatus classify(int daysSinceLastActivity, boolean closedByCustomer) {
        if (closedByCustomer) {
            return AccountStatus.CLOSED;
        }
        return daysSinceLastActivity >= 365 ? AccountStatus.DORMANT : AccountStatus.ACTIVE;
    }

    /** Renamed from canWithdraw for clarity. */
    public static boolean isWithdrawalAllowed(AccountStatus status) {
        return switch (status) {
            case ACTIVE -> true;
            case DORMANT, CLOSED -> false;
        };
    }
}
