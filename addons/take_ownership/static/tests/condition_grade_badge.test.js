import { defineMailModels } from "@mail/../tests/mail_test_helpers";
import { expect, test } from "@odoo/hoot";
import { queryAllTexts } from "@odoo/hoot-dom";
import { defineModels, fields, models, mountView } from "@web/../tests/web_test_helpers";

class Product extends models.Model {
    _name = "product.template";

    name = fields.Char();
    condition_grade = fields.Selection({
        selection: [
            ["a", "A (like new)"],
            ["b", "B (light wear)"],
            ["c", "C (visible wear)"],
            ["parts", "Parts (for repair)"],
        ],
    });

    _records = [
        { id: 1, name: "Phone A", condition_grade: "a" },
        { id: 2, name: "Phone B", condition_grade: "b" },
        { id: 3, name: "Phone C", condition_grade: "c" },
        { id: 4, name: "Phone for parts", condition_grade: "parts" },
        { id: 5, name: "Repair", condition_grade: false },
    ];
}

defineMailModels();
defineModels([Product]);

test("list view shows a badge with its own class and label for each grade", async () => {
    await mountView({
        resModel: "product.template",
        type: "list",
        arch: `
            <list>
                <field name="name"/>
                <field name="condition_grade" widget="condition_grade_badge"/>
            </list>`,
    });

    expect(".o_data_row").toHaveCount(5);
    expect(queryAllTexts(".badge.o_take_ownership_grade")).toEqual([
        "A (like new)",
        "B (light wear)",
        "C (visible wear)",
        "Parts (for repair)",
    ]);
    for (const [index, grade] of ["a", "b", "c", "parts"].entries()) {
        expect(`.o_data_row:eq(${index}) .badge`).toHaveClass(`o_take_ownership_grade_${grade}`);
    }
    expect(".o_data_row:eq(4) .badge").toHaveCount(0);
});

test("kanban card shows the badge", async () => {
    await mountView({
        resModel: "product.template",
        type: "kanban",
        arch: `
            <kanban>
                <templates>
                    <t t-name="card">
                        <field name="name"/>
                        <field name="condition_grade" widget="condition_grade_badge"/>
                    </t>
                </templates>
            </kanban>`,
        domain: [["id", "in", [2, 5]]],
    });

    expect(".o_kanban_record:not(.o_kanban_ghost)").toHaveCount(2);
    expect(".o_kanban_record:contains(Phone B) .badge").toHaveClass("o_take_ownership_grade_b");
    expect(".o_kanban_record:contains(Phone B) .badge").toHaveText("B (light wear)");
    expect(".o_kanban_record:contains(Repair) .badge").toHaveCount(0);
});
