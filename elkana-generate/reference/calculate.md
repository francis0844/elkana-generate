# Calculate the cost of a sliced print

Run `$elkana-generate calculate` (Claude Code: `/elkana-generate calculate`) after discussing
a sliced model. An optional design name or sliced 3MF path can select a different model.
This command is read-only and needs no CAD, previews, printing or publishing.

## Resolve the slice

- Use the latest sliced version of the model discussed in the current chat, including a just-revised
  or re-sliced version. Use its actual slicer report, or inspect its sliced 3MF when accessible.
  For Bambu 3MFs, the slice data and per-plate estimates are described in `tools/product.py`
  (`read_3mf`) and `tools/clicker_slice.py`. Use matching product metadata only when it represents
  the same slice and quantity.
- Establish total filament consumption in grams (model, supports, brim, flushing and prime tower
  included in the slicer's total), print duration, filament material, and number of complete sellable
  items produced. Use the actual total without counting waste twice. Convert minutes and seconds
  to fractional hours. For different prints, sum their time and filament consumption once each.
- One assembly (e.g. clicker body and cap) counts as one item. For a batch of identical finished
  items, divide shared print costs by the complete item count, then apply per-item allowances.
  If several different designs share a plate, calculate the batch total and use individual sliced
  orders for individual prices when available. Label any allocation of shared time and waste.
- When the chat contains several alternatives, use the one last selected or revised by the user.
  If the target or essential slice data cannot be determined, ask only for what is missing. For
  unsliced models, ask for the slice results. Never substitute raw STL weight or a guessed print time.
- For made-to-order designs with different colour or assembly combinations, use the exact selected
  slice; if only a range of valid single-order estimates is available, report a price range using
  the corresponding scenarios and identify the source.

## Rates (Philippine pesos)

| Cost | Rate |
|---|---:|
| PETG filament | ₱600/kg (₱0.60/g) |
| PLA filament | Use the user's stated price per kg; ask if unknown |
| Printer recovery | ₱1.50/print hour |
| Electricity | ₱16/kWh |
| PLA average power | 0.20 kW (₱3.20/hour) |
| PETG average power | 0.25 kW (₱4.00/hour) |
| Maintenance work allowance | ₱1.00/print hour |
| Packaging | ₱2.00/finished item |
| Operating allowance | ₱5.00/finished item |
| Contribution margin | 2% of selling price |
| Failed-attempt allowance | 1% of selling price |

For mixed-material orders, price each material's consumed grams at its own rate and use the
power rate for each separately sliced print. For a mixed PLA/PETG print, use PETG's 0.25 kW
as a conservative estimate and state that assumption. Ask for rates for other materials if needed.

## Calculation

Let `n` be the number of complete items in the selected print or order. For each print, use:

- Filament = sum of (grams of each material × price per kg / 1,000).
- Printer recovery = print hours × ₱1.50.
- Electricity = print hours × average kW × ₱16.
- Maintenance = print hours × ₱1.00.

Sum those costs across the required prints. Add packaging (`n × ₱2`) and operating
allowance (`n × ₱5`) to get the base production cost.

```
calculated total price = base production cost / (1 - 0.02 - 0.01)
contribution margin = calculated total price * 0.02
failed-attempt allowance = calculated total price * 0.01
calculated price per item = calculated total price / n
```

The percentages are shares of the final price. For an all-PETG order with total grams `g`
and total print hours `h`, this simplifies to:

```
calculated price per item = (0.60*g + 6.50*h + 7*n) / (0.97*n)
```

For example, a single PETG item weighing 50 g including waste with 3 hours of print time
has a base cost of ₱56.50 and a calculated price of ₱58.25. Keep full precision during
calculation and display pesos to two decimal places.

## Report

Identify the exact model/slice and its material, grams, print time and complete item count.
Show a table of every cost component, including the contribution margin and failed-attempt
allowance, then the base production cost, calculated total price and calculated price per
finished item. For one item the total and per-item price are the same. Show any missing
rates or assumptions clearly. If the user supplies a cost ceiling, compare the price per
item with it. Extra hardware (switches, keyrings, magnets, etc.) is outside this formula.
