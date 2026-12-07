# Báo cáo đối chứng 4 chế độ cắt tỉa DOM (`verify_dom_modes.py`)

- **Số dòng đánh giá:** 96
- **Giới hạn byte:** 100000
- **Các trần token:** [1000, 3000, 6000]
- **Chế độ:** full, tag_filter, task_only, task_condition

| Ca | Pha | Chế độ | Trần token | Trạng thái | Nút (giữ/nguồn) | Byte DOM | Regex JSON | Regex dòng cũ | Token Gemini | Vượt trần `full` | Bằng chứng (hợp lệ/khả dụng/tổng) | Thiếu |
|---|---|---|---:|---|---|---:|---:|---:|---:|---|---|---|
| GH-02 | before | `full` | 1000 | ok | 80/80 | 15793 | 7679 | 2847 | 4902 | YES (token) | 2/2/2 | — |
| GH-02 | before | `tag_filter` | 1000 | ok | 9/80 | 1845 | 887 | 2785 | 511 | no | 0/2/2 | cart_item_quantity_samsung_s24_ultra, cart_item_quantity_iphone_16 |
| GH-02 | before | `task_only` | 1000 | ok | 12/80 | 2121 | 1058 | 1394 | 654 | no | 0/2/2 | cart_item_quantity_samsung_s24_ultra, cart_item_quantity_iphone_16 |
| GH-02 | before | `task_condition` | 1000 | ok | 13/80 | 2624 | 1280 | 1394 | 812 | no | 2/2/2 | — |
| GH-02 | before | `full` | 3000 | ok | 80/80 | 15793 | 7679 | 2847 | 4902 | YES (token) | 2/2/2 | — |
| GH-02 | before | `tag_filter` | 3000 | ok | 39/80 | 7458 | 3646 | 2785 | 2235 | no | 2/2/2 | — |
| GH-02 | before | `task_only` | 3000 | ok | 49/80 | 9107 | 4515 | 1394 | 2771 | no | 2/2/2 | — |
| GH-02 | before | `task_condition` | 3000 | ok | 49/80 | 9107 | 4515 | 1394 | 2771 | no | 2/2/2 | — |
| GH-02 | before | `full` | 6000 | ok | 80/80 | 15793 | 7679 | 2847 | 4902 | no | 2/2/2 | — |
| GH-02 | before | `tag_filter` | 6000 | ok | 78/80 | 15488 | 7533 | 2785 | 4817 | no | 2/2/2 | — |
| GH-02 | before | `task_only` | 6000 | ok | 49/80 | 9107 | 4515 | 1394 | 2771 | no | 2/2/2 | — |
| GH-02 | before | `task_condition` | 6000 | ok | 49/80 | 9107 | 4515 | 1394 | 2771 | no | 2/2/2 | — |
| GH-02 | after | `full` | 1000 | ok | 80/80 | 15800 | 7682 | 2847 | 4927 | YES (token) | 2/2/2 | — |
| GH-02 | after | `tag_filter` | 1000 | ok | 9/80 | 1845 | 887 | 2817 | 511 | no | 0/2/2 | cart_item_quantity_samsung_s24_ultra, cart_item_quantity_iphone_16 |
| GH-02 | after | `task_only` | 1000 | ok | 12/80 | 2121 | 1058 | 1426 | 654 | no | 0/2/2 | cart_item_quantity_samsung_s24_ultra, cart_item_quantity_iphone_16 |
| GH-02 | after | `task_condition` | 1000 | ok | 14/80 | 2745 | 1345 | 1426 | 846 | no | 2/2/2 | — |
| GH-02 | after | `full` | 3000 | ok | 80/80 | 15800 | 7682 | 2847 | 4927 | YES (token) | 2/2/2 | — |
| GH-02 | after | `tag_filter` | 3000 | ok | 39/80 | 7474 | 3650 | 2817 | 2238 | no | 2/2/2 | — |
| GH-02 | after | `task_only` | 3000 | ok | 50/80 | 9271 | 4592 | 1426 | 2815 | no | 2/2/2 | — |
| GH-02 | after | `task_condition` | 3000 | ok | 50/80 | 9271 | 4592 | 1426 | 2815 | no | 2/2/2 | — |
| GH-02 | after | `full` | 6000 | ok | 80/80 | 15800 | 7682 | 2847 | 4927 | no | 2/2/2 | — |
| GH-02 | after | `tag_filter` | 6000 | ok | 79/80 | 15652 | 7610 | 2817 | 4885 | no | 2/2/2 | — |
| GH-02 | after | `task_only` | 6000 | ok | 50/80 | 9271 | 4592 | 1426 | 2815 | no | 2/2/2 | — |
| GH-02 | after | `task_condition` | 6000 | ok | 50/80 | 9271 | 4592 | 1426 | 2815 | no | 2/2/2 | — |
| GH-06 | before | `full` | 1000 | ok | 80/80 | 15793 | 7679 | 2847 | 4886 | YES (token) | 3/3/3 | — |
| GH-06 | before | `tag_filter` | 1000 | ok | 9/80 | 1845 | 887 | 2785 | 511 | no | 0/3/3 | cart_item_presence_samsung_s24_ultra, cart_item_quantity_iphone_16, cart_heading |
| GH-06 | before | `task_only` | 1000 | ok | 13/80 | 2840 | 1351 | 1422 | 935 | no | 1/3/3 | cart_item_quantity_iphone_16, cart_heading |
| GH-06 | before | `task_condition` | 1000 | ok | 9/80 | 2402 | 1104 | 1452 | 808 | no | 3/3/3 | — |
| GH-06 | before | `full` | 3000 | ok | 80/80 | 15793 | 7679 | 2847 | 4886 | YES (token) | 3/3/3 | — |
| GH-06 | before | `tag_filter` | 3000 | ok | 39/80 | 7458 | 3646 | 2785 | 2235 | no | 2/3/3 | cart_item_presence_samsung_s24_ultra |
| GH-06 | before | `task_only` | 3000 | ok | 25/80 | 5008 | 2444 | 1422 | 1583 | no | 1/3/3 | cart_item_quantity_iphone_16, cart_heading |
| GH-06 | before | `task_condition` | 3000 | ok | 27/80 | 5554 | 2707 | 1452 | 1750 | no | 3/3/3 | — |
| GH-06 | before | `full` | 6000 | ok | 80/80 | 15793 | 7679 | 2847 | 4886 | no | 3/3/3 | — |
| GH-06 | before | `tag_filter` | 6000 | ok | 78/80 | 15488 | 7533 | 2785 | 4801 | no | 3/3/3 | — |
| GH-06 | before | `task_only` | 6000 | ok | 50/80 | 9800 | 4801 | 1422 | 3045 | no | 2/3/3 | cart_heading |
| GH-06 | before | `task_condition` | 6000 | ok | 51/80 | 10046 | 4923 | 1452 | 3120 | no | 3/3/3 | — |
| GH-06 | after | `full` | 1000 | ok | 72/72 | 14211 | 6937 | 2533 | 4414 | YES (token) | 3/3/3 | — |
| GH-06 | after | `tag_filter` | 1000 | ok | 17/72 | 3188 | 1572 | 2503 | 909 | no | 0/3/3 | cart_item_presence_samsung_s24_ultra, cart_item_quantity_iphone_16, cart_heading |
| GH-06 | after | `task_only` | 1000 | ok | 10/72 | 2216 | 1067 | 1140 | 735 | no | 1/3/3 | cart_item_quantity_iphone_16, cart_heading |
| GH-06 | after | `task_condition` | 1000 | ok | 13/72 | 2936 | 1420 | 1170 | 957 | no | 3/3/3 | — |
| GH-06 | after | `full` | 3000 | ok | 72/72 | 14211 | 6937 | 2533 | 4414 | YES (token) | 3/3/3 | — |
| GH-06 | after | `tag_filter` | 3000 | ok | 35/72 | 6471 | 3207 | 2503 | 1939 | no | 2/3/3 | cart_item_presence_samsung_s24_ultra |
| GH-06 | after | `task_only` | 3000 | ok | 43/72 | 8375 | 4133 | 1140 | 2608 | no | 2/3/3 | cart_heading |
| GH-06 | after | `task_condition` | 3000 | ok | 44/72 | 8621 | 4255 | 1170 | 2683 | no | 3/3/3 | — |
| GH-06 | after | `full` | 6000 | ok | 72/72 | 14211 | 6937 | 2533 | 4414 | no | 3/3/3 | — |
| GH-06 | after | `tag_filter` | 6000 | ok | 71/72 | 14063 | 6865 | 2503 | 4372 | no | 3/3/3 | — |
| GH-06 | after | `task_only` | 6000 | ok | 43/72 | 8375 | 4133 | 1140 | 2608 | no | 2/3/3 | cart_heading |
| GH-06 | after | `task_condition` | 6000 | ok | 44/72 | 8621 | 4255 | 1170 | 2683 | no | 3/3/3 | — |
| TK-03 | before | `full` | 1000 | ok | 168/168 | 36771 | 17987 | 7662 | 11655 | YES (token) | 1/1/1 | — |
| TK-03 | before | `tag_filter` | 1000 | ok | 10/168 | 2090 | 995 | 7644 | 567 | no | 0/1/1 | search_results |
| TK-03 | before | `task_only` | 1000 | ok | 11/168 | 1704 | 881 | 3126 | 504 | no | 0/1/1 | search_results |
| TK-03 | before | `task_condition` | 1000 | minimal_cluster_budget | —/168 | None | None | 3659 | N/A | no | 0/1/1 | search_results |
| TK-03 | before | `full` | 3000 | ok | 168/168 | 36771 | 17987 | 7662 | 11655 | YES (token) | 1/1/1 | — |
| TK-03 | before | `tag_filter` | 3000 | ok | 41/168 | 8167 | 4089 | 7644 | 2303 | no | 0/1/1 | search_results |
| TK-03 | before | `task_only` | 3000 | ok | 44/168 | 8984 | 4574 | 3126 | 2722 | no | 0/1/1 | search_results |
| TK-03 | before | `task_condition` | 3000 | ok | 23/168 | 8274 | 3731 | 3659 | 2755 | no | 1/1/1 | — |
| TK-03 | before | `full` | 6000 | ok | 168/168 | 36771 | 17987 | 7662 | 11655 | YES (token) | 1/1/1 | — |
| TK-03 | before | `tag_filter` | 6000 | ok | 83/168 | 16076 | 8171 | 7644 | 4964 | no | 0/1/1 | search_results |
| TK-03 | before | `task_only` | 6000 | ok | 87/168 | 18096 | 9049 | 3126 | 5663 | no | 0/1/1 | search_results |
| TK-03 | before | `task_condition` | 6000 | ok | 45/168 | 13716 | 6483 | 3659 | 4427 | no | 1/1/1 | — |
| TK-03 | after | `full` | 1000 | ok | 168/168 | 36633 | 17481 | 7144 | 11022 | YES (token) | 1/1/1 | — |
| TK-03 | after | `tag_filter` | 1000 | ok | 10/168 | 2122 | 1003 | 7126 | 575 | no | 0/1/1 | search_results |
| TK-03 | after | `task_only` | 1000 | ok | 11/168 | 1736 | 889 | 2910 | 512 | no | 0/1/1 | search_results |
| TK-03 | after | `task_condition` | 1000 | minimal_cluster_budget | —/168 | None | None | 3404 | N/A | no | 0/1/1 | search_results |
| TK-03 | after | `full` | 3000 | ok | 168/168 | 36633 | 17481 | 7144 | 11022 | YES (token) | 1/1/1 | — |
| TK-03 | after | `tag_filter` | 3000 | ok | 41/168 | 8205 | 4098 | 7126 | 2311 | no | 0/1/1 | search_results |
| TK-03 | after | `task_only` | 3000 | ok | 44/168 | 9086 | 4505 | 2910 | 2633 | no | 0/1/1 | search_results |
| TK-03 | after | `task_condition` | 3000 | ok | 23/168 | 8240 | 3685 | 3404 | 2629 | no | 1/1/1 | — |
| TK-03 | after | `full` | 6000 | ok | 168/168 | 36633 | 17481 | 7144 | 11022 | YES (token) | 1/1/1 | — |
| TK-03 | after | `tag_filter` | 6000 | ok | 83/168 | 16258 | 7940 | 7126 | 4690 | no | 0/1/1 | search_results |
| TK-03 | after | `task_only` | 6000 | ok | 87/168 | 18146 | 8860 | 2910 | 5397 | no | 0/1/1 | search_results |
| TK-03 | after | `task_condition` | 6000 | ok | 45/168 | 13752 | 6360 | 3404 | 4204 | no | 1/1/1 | — |
| TT-03 | before | `full` | 1000 | ok | 77/77 | 13802 | 6811 | 2831 | 3979 | YES (token) | 1/1/7 | checkout_review_heading, checkout_item_quantity_samsung_s24_ultra, checkout_item_quantity_iphone_16, checkout_subtotal, checkout_shipping, checkout_total |
| TT-03 | before | `tag_filter` | 1000 | ok | 9/77 | 1951 | 915 | 2721 | 525 | no | 0/1/7 | page_path, checkout_review_heading, checkout_item_quantity_samsung_s24_ultra, checkout_item_quantity_iphone_16, checkout_subtotal, checkout_shipping, checkout_total |
| TT-03 | before | `task_only` | 1000 | ok | 10/77 | 1758 | 888 | 1140 | 517 | no | 0/1/7 | page_path, checkout_review_heading, checkout_item_quantity_samsung_s24_ultra, checkout_item_quantity_iphone_16, checkout_subtotal, checkout_shipping, checkout_total |
| TT-03 | before | `task_condition` | 1000 | ok | 11/77 | 1997 | 1010 | 1165 | 589 | no | 1/1/7 | checkout_review_heading, checkout_item_quantity_samsung_s24_ultra, checkout_item_quantity_iphone_16, checkout_subtotal, checkout_shipping, checkout_total |
| TT-03 | before | `full` | 3000 | ok | 77/77 | 13802 | 6811 | 2831 | 3979 | YES (token) | 1/1/7 | checkout_review_heading, checkout_item_quantity_samsung_s24_ultra, checkout_item_quantity_iphone_16, checkout_subtotal, checkout_shipping, checkout_total |
| TT-03 | before | `tag_filter` | 3000 | ok | 38/77 | 6751 | 3323 | 2721 | 1895 | no | 0/1/7 | page_path, checkout_review_heading, checkout_item_quantity_samsung_s24_ultra, checkout_item_quantity_iphone_16, checkout_subtotal, checkout_shipping, checkout_total |
| TT-03 | before | `task_only` | 3000 | ok | 42/77 | 7515 | 3765 | 1140 | 2240 | no | 0/1/7 | page_path, checkout_review_heading, checkout_item_quantity_samsung_s24_ultra, checkout_item_quantity_iphone_16, checkout_subtotal, checkout_shipping, checkout_total |
| TT-03 | before | `task_condition` | 3000 | ok | 43/77 | 7754 | 3887 | 1165 | 2312 | no | 1/1/7 | checkout_review_heading, checkout_item_quantity_samsung_s24_ultra, checkout_item_quantity_iphone_16, checkout_subtotal, checkout_shipping, checkout_total |
| TT-03 | before | `full` | 6000 | ok | 77/77 | 13802 | 6811 | 2831 | 3979 | no | 1/1/7 | checkout_review_heading, checkout_item_quantity_samsung_s24_ultra, checkout_item_quantity_iphone_16, checkout_subtotal, checkout_shipping, checkout_total |
| TT-03 | before | `tag_filter` | 6000 | ok | 76/77 | 13465 | 6664 | 2721 | 3900 | no | 1/1/7 | checkout_review_heading, checkout_item_quantity_samsung_s24_ultra, checkout_item_quantity_iphone_16, checkout_subtotal, checkout_shipping, checkout_total |
| TT-03 | before | `task_only` | 6000 | ok | 42/77 | 7515 | 3765 | 1140 | 2240 | no | 0/1/7 | page_path, checkout_review_heading, checkout_item_quantity_samsung_s24_ultra, checkout_item_quantity_iphone_16, checkout_subtotal, checkout_shipping, checkout_total |
| TT-03 | before | `task_condition` | 6000 | ok | 43/77 | 7754 | 3887 | 1165 | 2312 | no | 1/1/7 | checkout_review_heading, checkout_item_quantity_samsung_s24_ultra, checkout_item_quantity_iphone_16, checkout_subtotal, checkout_shipping, checkout_total |
| TT-03 | after | `full` | 1000 | ok | 77/77 | 14620 | 7166 | 2847 | 4283 | YES (token) | 7/7/7 | — |
| TT-03 | after | `tag_filter` | 1000 | ok | 9/77 | 1951 | 915 | 2737 | 525 | no | 0/7/7 | page_path, checkout_review_heading, checkout_item_quantity_samsung_s24_ultra, checkout_item_quantity_iphone_16, checkout_subtotal, checkout_shipping, checkout_total |
| TT-03 | after | `task_only` | 1000 | ok | 9/77 | 1584 | 798 | 1012 | 462 | no | 0/7/7 | page_path, checkout_review_heading, checkout_item_quantity_samsung_s24_ultra, checkout_item_quantity_iphone_16, checkout_subtotal, checkout_shipping, checkout_total |
| TT-03 | after | `task_condition` | 1000 | ok | 11/77 | 2723 | 1320 | 1245 | 849 | no | 7/7/7 | — |
| TT-03 | after | `full` | 3000 | ok | 77/77 | 14620 | 7166 | 2847 | 4283 | YES (token) | 7/7/7 | — |
| TT-03 | after | `tag_filter` | 3000 | ok | 38/77 | 7183 | 3503 | 2737 | 2060 | no | 2/7/7 | page_path, checkout_item_quantity_iphone_16, checkout_subtotal, checkout_shipping, checkout_total |
| TT-03 | after | `task_only` | 3000 | ok | 39/77 | 6965 | 3501 | 1012 | 2095 | no | 0/7/7 | page_path, checkout_review_heading, checkout_item_quantity_samsung_s24_ultra, checkout_item_quantity_iphone_16, checkout_subtotal, checkout_shipping, checkout_total |
| TT-03 | after | `task_condition` | 3000 | ok | 46/77 | 8858 | 4417 | 1245 | 2703 | no | 7/7/7 | — |
| TT-03 | after | `full` | 6000 | ok | 77/77 | 14620 | 7166 | 2847 | 4283 | no | 7/7/7 | — |
| TT-03 | after | `tag_filter` | 6000 | ok | 76/77 | 14283 | 7019 | 2737 | 4204 | no | 7/7/7 | — |
| TT-03 | after | `task_only` | 6000 | ok | 39/77 | 6965 | 3501 | 1012 | 2095 | no | 0/7/7 | page_path, checkout_review_heading, checkout_item_quantity_samsung_s24_ultra, checkout_item_quantity_iphone_16, checkout_subtotal, checkout_shipping, checkout_total |
| TT-03 | after | `task_condition` | 6000 | ok | 46/77 | 8858 | 4417 | 1245 | 2703 | no | 7/7/7 | — |
