# Power BI dashboard

Run the ETL first so the `warehouse` schema exists.

## 1. Connect
Power BI Desktop > Get data > PostgreSQL. Server `localhost:5432`, database `hotel`, user/password `hotel`.
Import: `dim_date`, `dim_guest`, `dim_room`, `fact_reservation`, `fact_room_night` (schema `warehouse`).

## 2. Relationships (many-to-one, single direction)
| From | To |
|---|---|
| fact_room_night.date | dim_date.date |
| fact_room_night.room_id | dim_room.room_id |
| fact_room_night.guest_id | dim_guest.guest_id |
| fact_reservation.check_in | dim_date.date |
| fact_reservation.room_id | dim_room.room_id |
| fact_reservation.guest_id | dim_guest.guest_id |

Mark `dim_date` as the date table.

## 3. DAX measures
```DAX
Room Revenue = SUM(fact_room_night[rate])
Nights Sold = COUNTROWS(fact_room_night)
Nights Available = COUNTROWS(dim_date) * COUNTROWS(dim_room)
Occupancy % = DIVIDE([Nights Sold], [Nights Available])
ADR = DIVIDE([Room Revenue], [Nights Sold])
RevPAR = DIVIDE([Room Revenue], [Nights Available])
Bookings = COUNTROWS(fact_reservation)
Cancellation % = DIVIDE(CALCULATE([Bookings], fact_reservation[status] = "cancelled"), [Bookings])
Avg Stay = CALCULATE(AVERAGE(fact_reservation[nights]), fact_reservation[status] = "checked_out")
Collected = SUM(fact_reservation[paid])
Outstanding = SUM(fact_reservation[outstanding])
```
`Nights Available` assumes the current room count for the whole period. Filter to dates up to today.

## 4. Suggested pages
1. **Executive**: cards for Revenue, Occupancy %, ADR, RevPAR; monthly revenue line.
2. **Rooms**: revenue and occupancy by room type; weekday vs weekend.
3. **Bookings**: bookings and cancellation % by source; average stay.
4. **Guests & finance**: revenue by country; collected vs outstanding.

Slicers on every page: year, month, room type.
