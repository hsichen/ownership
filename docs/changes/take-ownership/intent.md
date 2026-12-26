# Intent: Take Ownership

## Problem

Take Ownership sells refurbished laptops, phones and tablets. Odoo has nowhere to record a device's condition or its battery health, so staff keep them in a spreadsheet and customers can't see them in the web shop. The back office also looks like any other copy of Odoo.

## Proposed outcome

Every physical product has a condition grade: A (like new), B (light wear), C (visible wear) or Parts (for repair). The product form requires it. Services and combos have no grade. Goods that arrive another way, such as an import, can lack a grade and then show no badge. The same model in two grades is two products, each with its own page, price, photo, grade and battery health. Phones, laptops and tablets also have a battery health percentage. The grade shows as a colored badge on the product form, the product list and the kanban cards. Battery health shows as a progress bar on the form and the list. Staff can filter and group products by grade. The web shop's product page shows the grade and the battery health. The back office uses the Take Ownership brand from the brand skill, with a Midnight navbar, in light mode only.

## Constraints

- All of it goes in a new addon, addons/take_ownership. Odoo's own modules don't change.
- The sample data has the ten devices in docs/photos/, with their photos and with grades, battery figures and prices of your choosing, in Laptops, Phones, Tablets and Accessories. The photo credits in docs/photos/CREDITS.md go with the photos.
- The sample data archives the demo products that come with Odoo, so the shop shows only our devices. Back-office product lists show our devices plus Odoo's Donation and Standard delivery products, which stay active: they aren't demo products, and Odoo's checkout and donation features use them.

## Not in this change

- Grades on quotes, orders, invoices or PDFs
- The web shop's theme, the point of sale and the logo
- A grade for each serial number, or for each variant of a product
- Dark mode

## Success criteria

1. The addon installs on the shop's database and its tests pass.
2. The sample devices show their photo, grade and battery health in each place above.
3. The back office is in the Take Ownership brand.
