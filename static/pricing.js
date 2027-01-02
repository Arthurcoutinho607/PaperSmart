const manual = document.querySelector("#manual-price");
const automatic = document.querySelector("#automatic-price");
const warning = document.querySelector("#manual-warning");
const preview = document.querySelector("#preview");
const form = manual.closest("form");
const fields = form.elements;
const currency = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });

function hundredths(value) {
    const text = value.trim().replace(",", ".");
    if (!/^\d{1,6}(\.\d{1,2})?$/.test(text)) return NaN;
    return Math.round(Number(text) * 100);
}

function updatePricing() {
    const auto = fields.pricing_mode.value === "automatic";
    manual.hidden = auto;
    automatic.hidden = !auto;
    if (warning) warning.hidden = auto;
    fields.price.required = !auto;
    fields.cost_price.required = auto;
    fields.markup.required = auto;
    if (!auto) return;

    // Preview only. Flask recalculates the authoritative price on save.
    const cost = hundredths(fields.cost_price.value);
    const markup = hundredths(fields.markup.value);
    const cents = Math.round(cost * (10000 + markup) / 10000);
    if (cents > 99999999) {
        preview.value = "Acima de R$ 999.999,99";
    } else {
        preview.value = cents > 0 ? currency.format(cents / 100) : "—";
    }
}

form.addEventListener("input", updatePricing);
window.addEventListener("pageshow", updatePricing);
updatePricing();
