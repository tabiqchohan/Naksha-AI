| Item | Quantity | Unit | Quantity source | Source CBM entity IDs | Rate key | Rate | Subtotal | Formula |
|---|---:|---|---|---|---|---:|---:|---|
| Foundation excavation | 57.375 | cu ft | derived | wall_ground_south, wall_ground_west, wall_upper_south | excavation | 120.0 | 6885.0 | sum(deduped wall length x wall thickness x footing width factor x foundation depth) |
| Footing and tie-beam concrete | 57.375 | cu ft | derived | wall_ground_south, wall_ground_west, wall_upper_south | footing_concrete | 850.0 | 48768.75 | sum(deduped wall length x wall thickness x footing width factor x foundation depth) |
| Plain cement concrete under foundation | 9.5625 | cu ft | derived | wall_ground_south, wall_ground_west, wall_upper_south | pcc | 450.0 | 4303.12 | foundation footprint area x PCC thickness |
| Floor slab concrete | 270.0 | cu ft | measured | slab_ground, slab_upper | slab_concrete | 920.0 | 248400.0 | sum(canonical slab polygon area x slab thickness) or room area x assumed thickness |
| Brick masonry units | 3560 | nos | derived | door_ground, door_upper, wall_ground_south, wall_ground_west, wall_upper_south, window_ground | bricks | 16.0 | 56960.0 | net wall volume / brick volume x (1 + brick wastage) |
| Reinforcing steel allowance | 1964.25 | kg | assumed | slab_ground, slab_upper, wall_ground_south, wall_ground_west, wall_upper_south | steel | 265.0 | 520526.25 | (slab concrete volume + footing concrete volume) x steel kg per cu ft |
| Cement for concrete | 37.4143 | bags | derived | slab_ground, slab_upper, wall_ground_south, wall_ground_west, wall_upper_south | cement | 1350.0 | 50509.3 | concrete volume x cement mix share / cement bag volume |
| Sand for concrete | 93.5357 | cu ft | derived | slab_ground, slab_upper, wall_ground_south, wall_ground_west, wall_upper_south | sand | 45.0 | 4209.11 | concrete volume x sand mix share |
| Aggregate / crush for concrete | 187.0714 | cu ft | derived | slab_ground, slab_upper, wall_ground_south, wall_ground_west, wall_upper_south | aggregate | 115.0 | 21513.21 | concrete volume x aggregate mix share |
| Wall and ceiling plaster | 735.0 | sq ft | derived | door_ground, door_upper, wall_ground_south, wall_ground_west, wall_upper_south, window_ground | plaster | 55.0 | 40425.0 | net wall face area x plaster faces |
| Floor finish | 378.0 | sq ft | measured | room_ground, room_upper | flooring | 280.0 | 105840.0 | sum(non-open room polygon areas) x (1 + flooring wastage) |
| Wall and ceiling paint | 735.0 | sq ft | derived | door_ground, door_upper, wall_ground_south, wall_ground_west, wall_upper_south, window_ground | paint | 0.0 | 0.0 | net wall face area x painted faces |
| Door units | 2 | nos | measured | door_ground, door_upper | door | 28000.0 | 56000.0 | count(cbm.openings where opening_type='door') |
| Window units | 1 | nos | measured | window_ground | window | 18000.0 | 18000.0 | count(cbm.openings where opening_type='window') |
| Ventilator units | 0 | nos | not_provided | n/a | ventilator | 6000.0 | 0.0 | count(cbm.openings where opening_type='ventilator') |
| Arch units | 0 | nos | not_provided | n/a | arch | 14000.0 | 0.0 | count(cbm.openings where opening_type='arch') |
| Roof finish | 283.5 | sq ft | measured | roof_main | roofing | 220.0 | 62370.0 | roof footprint from cbm.roof.polygon x (1 + roofing wastage) |
| Electrical allowance | 360.0 | sq ft | assumed | room_ground, room_upper | electrical | 140.0 | 50400.0 | covered area x electrical allowance per sq ft |
| Plumbing allowance | 360.0 | sq ft | assumed | room_ground, room_upper | plumbing | 180.0 | 64800.0 | covered area x plumbing allowance per sq ft |
