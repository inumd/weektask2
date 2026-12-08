import argparse
import datetime
import sys
from pathlib import Path

import FreeSimpleGUI as sg

import l1

if getattr(sys, "frozen", False):
    l1.DATA_FILE = Path(sys.executable).with_name("tasks.json")

ACTIONS = {
    "Додати": ("add", l1.add_task),
    "Змінити": ("edit", l1.edit_task),
    "Виконано": ("done", l1.mark_task),
    "Зняти позначку": ("undone", l1.mark_task),
    "Видалити": ("delete", l1.delete_task),
}


def make_window():
    sg.theme("LightBlue3")
    names = list(l1.DAYS.values())
    today = names[datetime.date.today().weekday()]
    layout = [
        [sg.Text("День:"),
         sg.Combo(names, default_value=today, key="-DAY-", size=(15, 1),
                  readonly=True, enable_events=True)],
        [sg.Listbox(values=[], size=(62, 8), key="-LIST-",
                    enable_events=True, expand_x=True)],
        [sg.Text("Завдання:"), sg.Input(key="-TEXT-", expand_x=True)],
        [sg.Button(name) for name in ACTIONS],
        [sg.Text("", key="-STATUS-", size=(60, 1))],
        [sg.Table(values=[[""] * 4], headings=["День", "Зроблено", "Не зроблено", "Прогрес"],
                  key="-TABLE-", num_rows=7, auto_size_columns=False,
                  col_widths=[14, 11, 13, 10], justification="center",
                  hide_vertical_scroll=True, expand_x=True)],
        [sg.ProgressBar(100, orientation="h", size=(40, 18), key="-BAR-", expand_x=True)],
        [sg.Text("", key="-TOTAL-", size=(60, 1))],
    ]
    return sg.Window("TaskHub - планер на тиждень", layout,
                     font=("Segoe UI", 11), finalize=True)


def refresh(window, week, day):
    """Оновлює список завдань, таблицю та прогрес тижня."""
    items = [f"{number}. {'✔' if task['done'] else '☐'} {task['text']}"
             for number, task in enumerate(week[day], 1)]
    window["-LIST-"].update(values=items)

    rows = []
    for key, name in l1.DAYS.items():
        done, left, percent, _ = l1.count_progress(week[key])
        rows.append([name, done, left, f"{percent}%" if week[key] else "-"])
    window["-TABLE-"].update(values=rows)

    all_tasks = [task for tasks in week.values() for task in tasks]
    done, left, percent, _ = l1.count_progress(all_tasks)
    window["-BAR-"].update(current_count=percent)
    window["-TOTAL-"].update(f"Тиждень: {percent}% | зроблено: {done}, не зроблено: {left}")


def main():
    try:
        week = l1.load_tasks()
    except (ValueError, OSError) as error:
        sg.popup_error(f"Помилка: {error}")
        return

    window = make_window()
    refresh(window, week, l1.get_day(window["-DAY-"].get()))

    while True:
        event, values = window.read()
        if event == sg.WIN_CLOSED:
            break

        day = l1.get_day(values["-DAY-"])
        selected = window["-LIST-"].get_indexes()

        if event == "-DAY-":
            window["-TEXT-"].update("")
            window["-STATUS-"].update("")
            refresh(window, week, day)
        elif event == "-LIST-" and selected:
            window["-TEXT-"].update(week[day][selected[0]]["text"])
        elif event in ACTIONS:
            command, handler = ACTIONS[event]
            args = argparse.Namespace(command=command, day=day, text=[values["-TEXT-"]])
            try:
                if command != "add":
                    if not selected:
                        raise ValueError("спочатку виберіть завдання зі списку")
                    args.number = str(selected[0] + 1)
                if command == "delete" and sg.popup_yes_no("Видалити вибране завдання?") != "Yes":
                    continue
                message = handler(week, args)
                l1.save_tasks(week)
            except (ValueError, OSError) as error:
                sg.popup_error(f"Помилка: {error}", title="Помилка")
                continue
            window["-TEXT-"].update("")
            window["-STATUS-"].update(message)
            refresh(window, week, day)

    window.close()


if __name__ == "__main__":
    main()