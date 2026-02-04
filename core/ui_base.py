import pygame
import pygame_gui
from pygame_gui.elements import UIPanel, UIButton, UIHorizontalSlider, UILabel, UIDropDownMenu

class SidebarUI:
    def __init__(self, manager, screen_size):
        self.manager = manager
        self.screen_size = screen_size
        self.sidebar_width = 320
        self.sidebar_visible = False
        self.sidebar_offset = -self.sidebar_width
        self.animation_speed = 1500 # Faster, snappier
        
        # UI State
        self.active_tab = "CONTROL"
        
        # Create sidebar panel with research-grade styling
        self.panel = UIPanel(
            relative_rect=pygame.Rect(self.sidebar_offset, 0, self.sidebar_width, screen_size[1]),
            manager=self.manager,
            starting_height=1,
            object_id="#research_sidebar"
        )

        # Tab Buttons
        tab_width = (self.sidebar_width - 20) // 3
        self.tab_btns = {
            "CONTROL": UIButton(pygame.Rect(10, 10, tab_width, 30), "CTRL", self.manager, self.panel, object_id="#tab_btn_active"),
            "ANALYSIS": UIButton(pygame.Rect(10 + tab_width, 10, tab_width, 30), "DATA", self.manager, self.panel, object_id="#tab_btn"),
            "GLOBAL": UIButton(pygame.Rect(10 + 2 * tab_width, 10, tab_width, 30), "LAB", self.manager, self.panel, object_id="#tab_btn")
        }

        # Toggle button (always visible)
        self.toggle_btn = UIButton(
            relative_rect=pygame.Rect(0, 20, 40, 40),
            text=">",
            manager=self.manager,
            starting_height=100, # Above panel anyway
            object_id="#toggle_sidebar"
        )

        self.controls = {"CONTROL": {}, "ANALYSIS": {}, "GLOBAL": {}}
        self.y_offsets = {"CONTROL": 50, "ANALYSIS": 50, "GLOBAL": 50}
        self.spacing = 15

    def set_tab(self, tab_name):
        self.active_tab = tab_name
        # Update button styles
        for name, btn in self.tab_btns.items():
            btn.change_object_id("#tab_btn_active" if name == tab_name else "#tab_btn")
        
        # Visibility management
        for tab, ctrls in self.controls.items():
            visible = (tab == tab_name)
            for ctrl in ctrls.values():
                if visible: ctrl.show()
                else: ctrl.hide()

    def toggle_sidebar(self):
        self.sidebar_visible = not self.sidebar_visible
        self.toggle_btn.set_text("<" if self.sidebar_visible else ">")

    def update(self, dt):
        target_offset = 0 if self.sidebar_visible else -self.sidebar_width
        if self.sidebar_offset != target_offset:
            direction = 1 if target_offset > self.sidebar_offset else -1
            self.sidebar_offset += direction * self.animation_speed * dt
            if (direction == 1 and self.sidebar_offset > target_offset) or \
               (direction == -1 and self.sidebar_offset < target_offset):
                self.sidebar_offset = target_offset
            
            self.panel.set_relative_position((self.sidebar_offset, 0))
            self.toggle_btn.set_relative_position((self.sidebar_offset + self.sidebar_width if self.sidebar_visible else 0, 20))

    def clear_controls(self, tab="CONTROL"):
        """Clears controls only for a specific tab, or all."""
        tabs_to_clear = [tab] if tab != "ALL" else ["CONTROL", "ANALYSIS", "GLOBAL"]
        for t in tabs_to_clear:
            for ctrl in self.controls[t].values():
                ctrl.kill()
            self.controls[t] = {}
            self.y_offsets[t] = 50

    def _add_to_tab(self, element, tab):
        self.controls[tab][f"{type(element).__name__}_{len(self.controls[tab])}"] = element
        if tab != self.active_tab:
            element.hide()
        return element

    def add_label(self, text, y_pos=None, tab="CONTROL", object_id=None):
        y = y_pos if y_pos is not None else self.y_offsets[tab]
        label = UILabel(pygame.Rect(15, y, 290, 25), text, self.manager, container=self.panel, object_id=object_id)
        if y_pos is None: self.y_offsets[tab] += 25 + self.spacing
        return self._add_to_tab(label, tab)

    def add_section_header(self, text, y_pos=None, tab="CONTROL"):
        return self.add_label(text.upper(), y_pos, tab, object_id="#section_header")

    def add_button(self, text, y_pos=None, height=35, tab="CONTROL", object_id=None):
        y = y_pos if y_pos is not None else self.y_offsets[tab]
        btn = UIButton(pygame.Rect(15, y, 290, height), text, self.manager, self.panel, object_id=object_id)
        if y_pos is None: self.y_offsets[tab] += height + self.spacing
        return self._add_to_tab(btn, tab)

    def add_slider(self, label_text, min_val, max_val, start_val, y_pos=None, tab="CONTROL"):
        y = y_pos if y_pos is not None else self.y_offsets[tab]
        full_text = f"{label_text}: {start_val:.2f}"
        label = self.add_label(full_text, y, tab=tab)
        
        slider = UIHorizontalSlider(
            relative_rect=pygame.Rect(15, y + 25, 290, 25),
            start_value=start_val,
            value_range=(min_val, max_val),
            manager=self.manager,
            container=self.panel
        )
        if y_pos is None: self.y_offsets[tab] += 55 + self.spacing
        
        slider.user_label = label_text
        slider.value_label = label
        return self._add_to_tab(slider, tab)

    def update_slider_labels(self):
        """Update the text of all slider labels to reflect current values."""
        for tab in self.controls:
            for ctrl in self.controls[tab].values():
                if isinstance(ctrl, UIHorizontalSlider) and hasattr(ctrl, 'value_label'):
                    val = ctrl.get_current_value()
                    # Formatting logic for cleaner readouts
                    if val == int(val): f_val = f"{int(val)}"
                    elif val < 0.01: f_val = f"{val:.4f}"
                    else: f_val = f"{val:.2f}"
                    ctrl.value_label.set_text(f"{ctrl.user_label}: {f_val}")

    def add_dropdown(self, options, current, y_pos=None, tab="CONTROL"):
        y = y_pos if y_pos is not None else self.y_offsets[tab]
        dropdown = UIDropDownMenu(
            options_list=options,
            starting_option=current,
            relative_rect=pygame.Rect(15, y, 290, 35),
            manager=self.manager,
            container=self.panel
        )
        if y_pos is None: self.y_offsets[tab] += 35 + self.spacing
        return self._add_to_tab(dropdown, tab)

    def add_text_box(self, text, y_pos=None, height=100, tab="CONTROL"):
        from pygame_gui.elements import UITextBox
        y = y_pos if y_pos is not None else self.y_offsets[tab]
        text_box = UITextBox(
            html_text=text,
            relative_rect=pygame.Rect(15, y, 290, height),
            manager=self.manager,
            container=self.panel
        )
        if y_pos is None: self.y_offsets[tab] += height + self.spacing
        return self._add_to_tab(text_box, tab)
