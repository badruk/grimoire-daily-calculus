# settings: status_mode=1
# env: TZ=UTC
# The widget in a notebook's frame. Run by tools/headless.sh.
# Hit ids: 1-3 topic, 10-12 level, 20-22 hint, answer, solution, 30-31 previous, next page,
# 40-42 the day before, today, the day after.
# The widget reads the computer's own clock, so its problems change by day, and whether a solution has a
# second page too: turning pages is left to the unit tests.
clock 1700000000
wait 3600
tap library add
tap library add.new-notebook
wait 100
tap 1564 2254
wait 300
expect screen is editor
tap panel widgets
wait 300
# (the runner cuts the long name of the menu row, so it is tapped by place)
tap 1400 1680
wait 500
expect editor.widget.0.error is
shot 01-question
tap panel widget.0.hit.22
wait 300
shot 02-derivative-solution
tap panel widget.0.hit.2
wait 300
shot 03-integral
tap panel widget.0.hit.12
wait 300
tap panel widget.0.hit.20
wait 300
shot 04-hard-hint
tap panel widget.0.hit.22
wait 300
shot 05-hard-solution
expect editor.widget.0.error is
tap panel widget.0.hit.42
wait 300
shot 07-tomorrow
tap panel widget.0.hit.41
wait 300
expect editor.widget.0.error is
shot 08-today-again
tap panel widget.0.hit.3
wait 300
shot 09-limit
quit
