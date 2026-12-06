package com.legacybank.accounts;

/** Account status rules used by the branch systems. */
public final class StatusRules {
    private StatusRules() {}

    public static AccountStatus classify(int daysSinceLastActivity, boolean closedByCustomer) {
        if (closedByCustomer) {
            return AccountStatus.CLOSED;
        }
        return daysSinceLastActivity >= 365 ? AccountStatus.DORMANT : AccountStatus.ACTIVE;
    }

    public static boolean canWithdraw(AccountStatus status) {
        return status == AccountStatus.ACTIVE;
    }
}
