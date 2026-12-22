select * from (values
    (0, 'NONE', 'No mode recorded', 'The unit is marked failed but the source gives no failure mode.'),
    (1, 'TWF', 'Tool wear', 'The tool failed or was replaced at the end of its life.'),
    (2, 'HDF', 'Heat dissipation', 'Too little temperature difference at low speed.'),
    (3, 'PWF', 'Power', 'Power was below 3500 W or above 9000 W.'),
    (4, 'OSF', 'Overstrain', 'Wear times torque was above the limit for the grade.'),
    (5, 'RNF', 'Random', 'Failure unrelated to the process settings.')
) as t (failure_mode_key, mode_code, mode_name, description)
