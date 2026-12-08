package distributest.api.filter;

public enum FilterRule {
    FREEZE("FREEZE"),
    DROP("DROP"),
    ACCEPT("ACCEPT");
    private final String rule;

    FilterRule(String rule) {
        this.rule = rule;
    }

    @Override
    public String toString() {
        return this.rule;
    }
}