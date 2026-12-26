import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { BadgeField, badgeField } from "@web/views/fields/badge/badge_field";

export class ConditionGradeBadge extends BadgeField {
    // A getter because the template of BadgeField reads this one
    get badgeClass() {
        const grade = this.props.record.data[this.props.name];
        return `o_take_ownership_grade o_take_ownership_grade_${grade}`;
    }
}

export const conditionGradeBadge = {
    ...badgeField,
    component: ConditionGradeBadge,
    displayName: _t("Condition grade badge"),
    supportedTypes: ["selection"],
    supportedOptions: [],
    fieldDependencies: [],
    extractProps: () => ({}),
};

registry.category("fields").add("condition_grade_badge", conditionGradeBadge);
