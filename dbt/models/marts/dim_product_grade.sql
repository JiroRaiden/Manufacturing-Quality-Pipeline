-- overstrain_limit is the published wear x torque limit for each grade.
select * from (values
    (1, 'L', 'Low', 11000),
    (2, 'M', 'Medium', 12000),
    (3, 'H', 'High', 13000)
) as t (product_grade_key, grade_code, grade_name, overstrain_limit_min_nm)
