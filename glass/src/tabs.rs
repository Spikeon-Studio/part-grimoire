//! The tabs of the glass after Visions: Illuminations (the pictures), Page (the words and the page text), and
//! Reagents (the BOM). Also the cast, the Parts window, and the large picture.

use std::path::{Path, PathBuf};
use std::time::Duration;

use gpui::{div, img, prelude::*, px, rgb, rgba, AnyElement, ClickEvent, Context, ObjectFit, SharedString};
use serde_json::{json, Value};

use crate::oracle::{ChapterData, PageData};
use crate::textfield::TextField;
use crate::{
    section, Field, FieldKind, Glass, Pending, Phase, Tab, AMBER, BORDER, GOLD, GREEN, INK, INK_DARK, LEATHER, MUTED,
    PANEL, PANEL_HI, PARCHMENT, PARCHMENT_EDGE, RED, TITLE_FONT,
};

const CAST_LOG_LINES: usize = 16;

impl Glass {
    // ------------------------------------------------------------ the data of the tabs

    /// Read the words, the BOM, and the page preview again (after a save, an edit, or a cast).
    pub(crate) fn load_meta(&mut self, cx: &mut Context<Self>) {
        self.ask(
            cx,
            |o| Ok::<_, String>((o.chapter()?, o.page()?)),
            |this, res, cx| match res {
                Ok((data, page)) => {
                    this.set_data(data, cx);
                    this.page = Some(page);
                }
                Err(e) => this.error = Some(e.into()),
            },
        );
    }

    fn set_data(&mut self, data: ChapterData, cx: &mut Context<Self>) {
        let mut wanted: Vec<(String, String, FieldKind, &str)> = Vec::new();
        for key in ["title", "version", "author", "license", "url", "description"] {
            let value = data.chapter.get(key).cloned().unwrap_or_default();
            wanted.push((format!("chapter\u{1f}{key}"), value, FieldKind::Text, ""));
        }
        for rite in &data.rites {
            wanted.push((format!("rites\u{1f}{}\u{1f}title", rite.key), rite.title.clone(), FieldKind::Text, ""));
            wanted.push((format!("rites\u{1f}{}\u{1f}text", rite.key), rite.text.clone(), FieldKind::Text, ""));
        }
        wanted.push(("materia\u{1f}name".into(), data.materia.name.clone(), FieldKind::Text, ""));
        wanted.push(("materia\u{1f}density".into(), number(Some(data.materia.density)), FieldKind::Number, ""));
        wanted.push(("materia\u{1f}price_per_kg".into(), number(Some(data.materia.price_per_kg)), FieldKind::Number, ""));
        for line in &data.reagents {
            let base = format!("reagents\u{1f}{}\u{1f}", line.name);
            wanted.push((format!("{base}price"), number(line.price), FieldKind::Number, ""));
            wanted.push((format!("{base}pack"), line.pack.map(|p| p.to_string()).unwrap_or_default(), FieldKind::Whole, ""));
            wanted.push((format!("{base}url"), line.url.clone(), FieldKind::Text, ""));
            wanted.push((format!("{base}notes"), line.notes.clone(), FieldKind::Text, ""));
        }
        self.fields.clear();
        for (path, value, kind, placeholder) in wanted {
            let text = value.clone();
            let input = cx.new(|cx| TextField::new(text, placeholder, cx));
            self.fields.insert(path, Field { input, original: value, kind });
        }
        self.data = Some(data);
    }

    fn field_text(&self, path: &str, cx: &gpui::App) -> Option<String> {
        self.fields.get(path).map(|f| f.input.read(cx).text())
    }

    /// The changes of the fields whose path starts with one of `prefixes`, as oracle edits.
    fn changes(&self, prefixes: &[&str], cx: &gpui::App) -> Result<Vec<Value>, String> {
        let mut out = Vec::new();
        for (path, field) in &self.fields {
            if !prefixes.iter().any(|p| path.starts_with(p)) {
                continue;
            }
            let text = field.input.read(cx).text();
            if text == field.original {
                continue;
            }
            let parts: Vec<&str> = path.split('\u{1f}').collect();
            let trimmed = text.trim();
            let value = if trimmed.is_empty() {
                Value::Null
            } else {
                match field.kind {
                    FieldKind::Text => json!(text),
                    FieldKind::Number => json!(trimmed
                        .parse::<f64>()
                        .map_err(|_| format!("{}: \"{trimmed}\" is not a number", parts.join(".")))?),
                    FieldKind::Whole => json!(trimmed
                        .parse::<i64>()
                        .map_err(|_| format!("{}: \"{trimmed}\" is not a whole number", parts.join(".")))?),
                }
            };
            out.push(json!({"path": parts, "value": value}));
        }
        Ok(out)
    }

    fn fields_dirty(&self, prefixes: &[&str], cx: &gpui::App) -> bool {
        self.fields.iter().any(|(path, f)| {
            prefixes.iter().any(|p| path.starts_with(p)) && f.input.read(cx).text() != f.original
        })
    }

    fn save_fields(&mut self, prefixes: &'static [&'static str], cx: &mut Context<Self>) {
        let changes = match self.changes(prefixes, cx) {
            Ok(c) if c.is_empty() => return,
            Ok(c) => c,
            Err(e) => {
                self.error = Some(e.into());
                cx.notify();
                return;
            }
        };
        self.busy = Some("Writing the rubric…".into());
        self.error = None;
        self.notice = None;
        cx.notify();
        let want = self.view().map(|v| v.key.clone());
        self.ask(
            cx,
            move |o| Ok::<_, String>((o.edit(changes)?, o.views()?, o.page()?)),
            move |this, res, cx| {
                this.busy = None;
                match res {
                    Ok((data, chapter, page)) => {
                        this.set_data(data, cx);
                        this.page = Some(page);
                        let dirty_view = this.dirty();
                        if !dirty_view {
                            let index = want
                                .and_then(|k| chapter.views.iter().position(|v| v.key == k))
                                .unwrap_or(0);
                            this.chapter = Some(chapter);
                            this.select(index, cx);
                        } else {
                            this.chapter = Some(chapter);
                        }
                        this.notice = Some(SharedString::from(format!(
                            "Saved in {}. The next cast uses it.",
                            crate::file_name(&this.data.as_ref().map(|d| d.file.clone()).unwrap_or_default())
                        )));
                    }
                    Err(e) => this.error = Some(format!("The rubric did not change: {e}").into()),
                }
            },
        );
    }

    fn reset_fields(&mut self, prefixes: &[&str], cx: &mut Context<Self>) {
        if let Some(data) = self.data.clone() {
            let keep: Vec<(String, Field)> = std::mem::take(&mut self.fields).into_iter().collect();
            self.set_data(data, cx);
            // Keep the fields of the other tabs as they are.
            for (path, field) in keep {
                if !prefixes.iter().any(|p| path.starts_with(p)) {
                    self.fields.insert(path, field);
                }
            }
            cx.notify();
        }
    }

    fn field(&self, path: &str) -> AnyElement {
        match self.fields.get(path) {
            Some(f) => div().flex_1().min_w_0().child(f.input.clone()).into_any_element(),
            None => div().into_any_element(),
        }
    }

    // ------------------------------------------------------------ the tab bar and the cast

    pub(crate) fn tab_bar(&self, cx: &mut Context<Self>) -> impl IntoElement {
        let tabs = [
            (Tab::Visions, "Visions", "The cameras and the exploded views"),
            (Tab::Illuminations, "Illuminations", "All the pictures of the last cast"),
            (Tab::Page, "Page", "The words and the page text"),
            (Tab::Reagents, "Reagents", "The bill of materials"),
        ];
        let mut bar = div().flex().gap_1().px_3().pt_2().bg(rgb(PANEL)).border_b_1().border_color(rgb(BORDER));
        for (i, (tab, label, hint)) in tabs.into_iter().enumerate() {
            let active = self.tab == tab;
            bar = bar.child(
                div()
                    .id(("tab", i))
                    .px_4()
                    .py_1p5()
                    .rounded_t_md()
                    .border_1()
                    .border_b_0()
                    .border_color(rgb(if active { GOLD } else { BORDER }))
                    .bg(rgb(if active { LEATHER } else { PANEL }))
                    .cursor_pointer()
                    .hover(|s| s.bg(rgb(PANEL_HI)))
                    .on_click(cx.listener(move |t, _: &ClickEvent, _, cx| {
                        if t.tab != tab {
                            t.guard(Pending::Tab(tab), cx);
                        }
                    }))
                    .child(
                        div()
                            .font_family(TITLE_FONT)
                            .text_color(rgb(if active { GOLD } else { MUTED }))
                            .child(label),
                    )
                    .child(div().text_xs().text_color(rgb(MUTED)).child(hint)),
            );
        }
        bar
    }

    pub(crate) fn cast_controls(&self, ready: bool, cx: &mut Context<Self>) -> impl IntoElement {
        let all = self.cast_all;
        let manifest = self.cast_manifest;
        let many = self.chapter.as_ref().is_some_and(|c| c.aspects.len() > 1);
        div()
            .flex()
            .gap_1()
            .when(many, |d| {
                d.child(self.button("cast-all", if all { "☑ All aspects" } else { "☐ All aspects" }, true, cx, |t, cx| {
                    t.cast_all = !t.cast_all;
                    cx.notify();
                }))
            })
            .child(self.button(
                "cast-manifest",
                if manifest { "☑ Bambu Studio" } else { "☐ Bambu Studio" },
                true,
                cx,
                |t, cx| {
                    t.cast_manifest = !t.cast_manifest;
                    cx.notify();
                },
            ))
            .child(
                self.button("cast", if self.casting { "Casting…" } else { "Cast" }, ready && !self.casting, cx, |t, cx| {
                    t.start_cast(cx)
                })
                .when(ready && !self.casting, |b| b.bg(rgb(GOLD)).text_color(rgb(INK_DARK)).border_color(rgb(GOLD))),
            )
    }

    fn start_cast(&mut self, cx: &mut Context<Self>) {
        if self.dirty() || self.fields_dirty(&[""], cx) {
            self.warning = Some("Save or reset your changes before the cast.".into());
            self.error = Some("Save or reset your changes before the cast.".into());
            cx.notify();
            return;
        }
        self.casting = true;
        self.error = None;
        self.notice = None;
        if let Ok(mut log) = self.cast_log.lock() {
            log.clear();
        }
        let log = self.cast_log.clone();
        let (all, manifest) = (self.cast_all, self.cast_manifest);
        let want = self.view().map(|v| v.key.clone());
        self.ask(
            cx,
            move |o| {
                o.cast(all, manifest, &mut |line| {
                    if let Ok(mut l) = log.lock() {
                        l.push(line);
                    }
                })
            },
            move |this, res, cx| {
                this.casting = false;
                match res {
                    Ok(chapter) => {
                        this.apply_chapter(chapter, want, cx);
                        this.push_log("The cast is complete.".into());
                    }
                    Err(e) => {
                        this.push_log(format!("ERROR: {e}"));
                        this.error = Some(format!("The cast failed: {e}").into());
                    }
                }
            },
        );
        // Draw the progress lines while the cast runs.
        cx.spawn(async move |this, cx| loop {
            cx.background_executor().timer(Duration::from_millis(300)).await;
            let going = this
                .update(cx, |t, cx| {
                    cx.notify();
                    t.casting
                })
                .unwrap_or(false);
            if !going {
                break;
            }
        })
        .detach();
        cx.notify();
    }

    fn push_log(&self, line: String) {
        if let Ok(mut l) = self.cast_log.lock() {
            l.push(line);
        }
    }

    pub(crate) fn cast_panel(&self, cx: &mut Context<Self>) -> Option<AnyElement> {
        let lines: Vec<String> = self.cast_log.lock().ok()?.clone();
        if lines.is_empty() {
            return None;
        }
        let tail: Vec<String> = lines.iter().rev().take(CAST_LOG_LINES).rev().cloned().collect();
        Some(
            div()
                .absolute()
                .bottom_3()
                .right_3()
                .w(px(560.))
                .p_3()
                .flex()
                .flex_col()
                .gap_1()
                .rounded_lg()
                .border_1()
                .border_color(rgb(GOLD))
                .bg(rgb(PANEL))
                .child(
                    div()
                        .flex()
                        .items_center()
                        .child(div().flex_1().font_family(TITLE_FONT).text_color(rgb(GOLD)).child(if self.casting {
                            "The cast"
                        } else {
                            "The last cast"
                        }))
                        .when(!self.casting, |d| {
                            d.child(self.button("cast-close", "Close", true, cx, |t, cx| {
                                if let Ok(mut l) = t.cast_log.lock() {
                                    l.clear();
                                }
                                cx.notify();
                            }))
                        }),
                )
                .children(tail.into_iter().map(|line| {
                    let colour = if line.starts_with("ERROR") {
                        RED
                    } else if line.starts_with("WARNING") {
                        AMBER
                    } else {
                        INK
                    };
                    div().text_xs().text_color(rgb(colour)).child(line)
                }))
                .into_any_element(),
        )
    }

    // ------------------------------------------------------------ Illuminations

    pub(crate) fn illuminations(&self, cx: &mut Context<Self>) -> impl IntoElement {
        let mut body = div().id("illuminations").flex_1().min_h_0().overflow_y_scroll().p_4().flex().flex_col().gap_3();
        body = body.children(self.messages());
        let Some(page) = &self.page else {
            return body.child(div().text_color(rgb(MUTED)).child("Reading the page…"));
        };
        body = body.child(page_state(page));
        if page.pictures.is_empty() {
            return body.child(div().text_color(rgb(MUTED)).child("The pages folder has no pictures. Click Cast to make them."));
        }
        let mut grid = div().flex().flex_wrap().gap_3();
        for (i, picture) in page.pictures.iter().enumerate() {
            let key = picture.key.clone();
            let path = picture.path.clone();
            let index = self.chapter.as_ref().and_then(|c| c.views.iter().position(|v| v.key == key));
            grid = grid.child(
                div()
                    .w(px(300.))
                    .flex()
                    .flex_col()
                    .gap_1()
                    .p_2()
                    .rounded_md()
                    .border_1()
                    .border_color(rgb(BORDER))
                    .bg(rgb(PANEL))
                    .child(
                        div()
                            .id(("picture", i))
                            .h(px(220.))
                            .flex()
                            .overflow_hidden()
                            .rounded_md()
                            .bg(rgb(PARCHMENT))
                            .p_2()
                            .cursor_pointer()
                            .on_click(cx.listener(move |t, _: &ClickEvent, _, cx| {
                                t.large = Some(path.clone());
                                cx.notify();
                            }))
                            .child(
                                img(PathBuf::from(picture.path.clone()))
                                    .size_full()
                                    .min_w_0()
                                    .min_h_0()
                                    .object_fit(ObjectFit::Contain),
                            ),
                    )
                    .child(
                        div()
                            .flex()
                            .items_center()
                            .gap_2()
                            .child(div().flex_1().text_sm().child(picture.label.clone()))
                            .children(index.map(|index| {
                                self.button(("edit-view", i), "Edit the camera", true, cx, move |t, cx| {
                                    t.tab = Tab::Visions;
                                    t.guard(Pending::Select(index), cx);
                                    cx.notify();
                                })
                            })),
                    ),
            );
        }
        body.child(grid)
    }

    pub(crate) fn large_modal(&self, cx: &mut Context<Self>) -> Option<AnyElement> {
        let path = self.large.clone()?;
        Some(
            div()
                .id("large")
                .absolute()
                .top_0()
                .left_0()
                .size_full()
                .p_8()
                .flex()
                .bg(rgba(0x000000c0))
                .on_click(cx.listener(|t, _: &ClickEvent, _, cx| {
                    t.large = None;
                    cx.notify();
                }))
                .child(
                    div()
                        .size_full()
                        .flex()
                        .rounded_lg()
                        .bg(rgb(PARCHMENT))
                        .p_4()
                        .child(img(PathBuf::from(path)).size_full().min_w_0().min_h_0().object_fit(ObjectFit::Contain)),
                )
                .into_any_element(),
        )
    }

    // ------------------------------------------------------------ Page

    pub(crate) fn page_tab(&self, cx: &mut Context<Self>) -> impl IntoElement {
        const PREFIXES: &[&str] = &["chapter\u{1f}", "rites\u{1f}"];
        let dirty = self.fields_dirty(PREFIXES, cx);
        let ready = matches!(self.phase, Phase::Ready) && self.busy.is_none() && !self.casting;
        let mut form = div()
            .id("page-form")
            .w(px(520.))
            .flex_none()
            .flex()
            .flex_col()
            .gap_2()
            .p_3()
            .overflow_y_scroll()
            .border_r_1()
            .border_color(rgb(BORDER))
            .bg(rgb(PANEL));
        form = form.child(
            div()
                .flex()
                .items_center()
                .gap_2()
                .child(div().flex_1().font_family(TITLE_FONT).text_lg().text_color(rgb(GOLD)).child("The words"))
                .when(dirty, |d| d.child(div().text_xs().text_color(rgb(AMBER)).child("Not saved")))
                .child(self.button("page-reset", "Reset", dirty && ready, cx, |t, cx| t.reset_fields(PREFIXES, cx)))
                .child(
                    self.button("page-save", "Save", dirty && ready, cx, |t, cx| t.save_fields(PREFIXES, cx))
                        .when(dirty && ready, |b| b.bg(rgb(GOLD)).text_color(rgb(INK_DARK)).border_color(rgb(GOLD))),
                ),
        );
        form = form.children(self.messages());
        form = form.child(section("The chapter"));
        for (key, label) in [
            ("title", "Title"),
            ("version", "Version"),
            ("author", "Author"),
            ("license", "License"),
            ("url", "Link"),
            ("description", "Description"),
        ] {
            form = form.child(labelled(label, self.field(&format!("chapter\u{1f}{key}"))));
        }
        if let Some(data) = &self.data {
            form = form.child(section("The rites"));
            for (n, rite) in data.rites.iter().enumerate() {
                let title_hint = if rite.incantation_title.is_empty() { rite.key.clone() } else { rite.incantation_title.clone() };
                form = form
                    .child(div().mt_1().text_sm().text_color(rgb(GOLD)).child(format!("Rite {}: {}", n + 1, rite.key)))
                    .child(labelled("Title", self.field(&format!("rites\u{1f}{}\u{1f}title", rite.key))))
                    .child(labelled("Text", self.field(&format!("rites\u{1f}{}\u{1f}text", rite.key))));
                if rite.title.is_empty() || rite.text.is_empty() {
                    form = form.child(div().text_xs().text_color(rgb(MUTED)).child(format!(
                        "An empty field uses the incantation: \"{title_hint}\"{}",
                        if rite.incantation_text.is_empty() { String::new() } else { format!(", \"{}\"", rite.incantation_text) }
                    )));
                }
            }
        }

        let mut preview = div().id("page-preview").flex_1().min_w_0().overflow_y_scroll().p_6();
        match &self.page {
            Some(page) => {
                preview = preview.child(page_state(page)).child(
                    div()
                        .mt_3()
                        .p_6()
                        .rounded_lg()
                        .bg(rgb(PARCHMENT))
                        .text_color(rgb(INK_DARK))
                        .flex()
                        .flex_col()
                        .gap_1()
                        .children(markdown(&self.field_preview(page, cx), Path::new(&page.folder))),
                );
            }
            None => preview = preview.child(div().text_color(rgb(MUTED)).child("Reading the page…")),
        }
        div().flex_1().min_h_0().flex().child(form).child(preview)
    }

    /// The page text with the words that are not saved yet: the preview follows the fields as you type.
    fn field_preview(&self, page: &PageData, cx: &gpui::App) -> String {
        let mut text = page.text.clone();
        let Some(data) = &self.data else { return text };
        let mut swap = |old: &str, new: &str| {
            if !old.is_empty() && old != new && !new.is_empty() {
                text = text.replacen(old, new, 1);
            }
        };
        for key in ["description"] {
            let old = data.chapter.get(key).cloned().unwrap_or_default();
            let new = self.field_text(&format!("chapter\u{1f}{key}"), cx).unwrap_or_default();
            swap(&old, &new);
        }
        for rite in &data.rites {
            let new = self.field_text(&format!("rites\u{1f}{}\u{1f}text", rite.key), cx).unwrap_or_default();
            let old = if rite.text.is_empty() { rite.incantation_text.clone() } else { rite.text.clone() };
            swap(&old, &new);
            let new = self.field_text(&format!("rites\u{1f}{}\u{1f}title", rite.key), cx).unwrap_or_default();
            let old = if rite.title.is_empty() { rite.incantation_title.clone() } else { rite.title.clone() };
            swap(&format!(": {old}\n"), &format!(": {new}\n"));
        }
        text
    }

    // ------------------------------------------------------------ Reagents

    pub(crate) fn reagents_tab(&self, cx: &mut Context<Self>) -> impl IntoElement {
        const PREFIXES: &[&str] = &["reagents\u{1f}", "materia\u{1f}"];
        let dirty = self.fields_dirty(PREFIXES, cx);
        let ready = matches!(self.phase, Phase::Ready) && self.busy.is_none() && !self.casting;
        let mut body = div().id("reagents").flex_1().min_h_0().overflow_y_scroll().p_4().flex().flex_col().gap_3();
        body = body.child(
            div()
                .flex()
                .items_center()
                .gap_2()
                .child(div().flex_1().font_family(TITLE_FONT).text_lg().text_color(rgb(GOLD)).child("The reagents"))
                .when(dirty, |d| d.child(div().text_xs().text_color(rgb(AMBER)).child("Not saved")))
                .child(self.button("bom-reset", "Reset", dirty && ready, cx, |t, cx| t.reset_fields(PREFIXES, cx)))
                .child(
                    self.button("bom-save", "Save", dirty && ready, cx, |t, cx| t.save_fields(PREFIXES, cx))
                        .when(dirty && ready, |b| b.bg(rgb(GOLD)).text_color(rgb(INK_DARK)).border_color(rgb(GOLD))),
                ),
        );
        body = body.children(self.messages());
        let Some(data) = &self.data else {
            return body.child(div().text_color(rgb(MUTED)).child("Reading the reagents…"));
        };

        body = body.child(section("The filament")).child(
            div()
                .flex()
                .gap_3()
                .child(labelled("Name", self.field("materia\u{1f}name")))
                .child(labelled("Density (g/cm³)", self.field("materia\u{1f}density")))
                .child(labelled("Price for each kg", self.field("materia\u{1f}price_per_kg"))),
        );

        const COLUMNS: [(&str, f32); 10] = [
            ("Item", 170.),
            ("Type", 110.),
            ("Qty", 44.),
            ("Used in", 110.),
            ("Pack price", 100.),
            ("Pack", 64.),
            ("Unit", 80.),
            ("Cost", 80.),
            ("Link", 220.),
            ("Notes", 200.),
        ];
        let header = div().flex().gap_2().pb_1().border_b_1().border_color(rgb(BORDER)).children(
            COLUMNS
                .iter()
                .map(|(name, w)| div().w(px(*w)).flex_none().text_xs().text_color(rgb(GOLD)).child(*name)),
        );
        let mut table = div().flex().flex_col().gap_1().child(header);
        for line in &data.reagents {
            let base = format!("reagents\u{1f}{}\u{1f}", line.name);
            let kind = match line.grams {
                Some(g) => format!("talisman, {g:.1} g"),
                None => line.kind.clone(),
            };
            let unpriced = line.cost.is_none();
            let cell = |w: f32, child: AnyElement| div().w(px(w)).flex_none().min_w_0().flex().items_center().child(child);
            let text = |t: String| div().text_sm().child(t).into_any_element();
            table = table.child(
                div()
                    .flex()
                    .gap_2()
                    .py_0p5()
                    .child(cell(COLUMNS[0].1, div().text_sm().text_color(rgb(if unpriced { AMBER } else { INK })).child(line.name.clone()).into_any_element()))
                    .child(cell(COLUMNS[1].1, div().text_xs().text_color(rgb(MUTED)).child(kind).into_any_element()))
                    .child(cell(
                        COLUMNS[2].1,
                        div()
                            .text_sm()
                            .child(line.qty.to_string())
                            .when(line.grams.is_none() && line.price.is_some(), |d| {
                                d.child(div().text_xs().text_color(rgb(MUTED)).child(format!("{} pk", line.packs)))
                            })
                            .into_any_element(),
                    ))
                    .child(cell(COLUMNS[3].1, div().text_xs().text_color(rgb(MUTED)).child(line.used_in.join(", ")).into_any_element()))
                    .child(cell(COLUMNS[4].1, self.field(&format!("{base}price"))))
                    .child(cell(COLUMNS[5].1, self.field(&format!("{base}pack"))))
                    .child(cell(COLUMNS[6].1, text(dollars(line.unit_price))))
                    .child(cell(COLUMNS[7].1, text(dollars(line.cost))))
                    .child(cell(COLUMNS[8].1, self.field(&format!("{base}url"))))
                    .child(cell(COLUMNS[9].1, self.field(&format!("{base}notes")))),
            );
        }
        table = table.child(
            div()
                .flex()
                .gap_2()
                .pt_1()
                .border_t_1()
                .border_color(rgb(BORDER))
                .child(div().flex_1().font_family(TITLE_FONT).text_color(rgb(GOLD)).child("Total"))
                .child(div().text_color(rgb(GOLD)).child(format!("${:.2}", data.total)))
                .child(div().text_sm().text_color(rgb(MUTED)).child(format!("· filament {:.1} g", data.grams))),
        );
        body = body.child(section("The list")).child(table);
        if !data.unpriced.is_empty() {
            body = body.child(div().text_sm().text_color(rgb(AMBER)).child(format!(
                "These reagents have no price: {}. Give each a pack price.",
                data.unpriced.join(", ")
            )));
        }
        body.child(div().text_xs().text_color(rgb(MUTED)).child(
            "The pack price is the price of one pack. The unit price is the pack price divided by the pack. A \
             talisman with no price costs its filament. An empty field removes the key from the rubric.",
        ))
    }

    // ------------------------------------------------------------ the Parts window

    pub(crate) fn parts_modal(&self, cx: &mut Context<Self>) -> Option<AnyElement> {
        if !self.parts_open || self.tab != Tab::Visions {
            return None;
        }
        let view = self.view()?;
        let mut list = div().flex().flex_col().gap_1();
        for (i, part) in view.parts.iter().enumerate() {
            let name = part.name.clone();
            let hidden = self.hidden.contains(&part.name);
            list = list.child(
                div()
                    .id(("part", i))
                    .flex()
                    .gap_2()
                    .px_2()
                    .py_1()
                    .rounded_md()
                    .cursor_pointer()
                    .hover(|s| s.bg(rgb(PANEL_HI)))
                    .on_click(cx.listener(move |t, _: &ClickEvent, _, cx| t.set_hidden(&name, !hidden, cx)))
                    .child(div().text_color(rgb(if hidden { MUTED } else { GREEN })).child(if hidden { "☐" } else { "☑" }))
                    .child(div().flex_1().text_color(rgb(if hidden { MUTED } else { INK })).child(part.name.clone()))
                    .child(div().text_xs().text_color(rgb(MUTED)).child(if hidden { "hidden" } else { "shown" })),
            );
        }
        Some(
            div()
                .id("parts-backdrop")
                .absolute()
                .top_0()
                .left_0()
                .size_full()
                .flex()
                .items_center()
                .justify_center()
                .bg(rgba(0x000000a0))
                .child(
                    div()
                        .id("parts-modal")
                        .w(px(420.))
                        .max_h(px(620.))
                        .overflow_y_scroll()
                        .p_4()
                        .flex()
                        .flex_col()
                        .gap_2()
                        .rounded_lg()
                        .border_1()
                        .border_color(rgb(GOLD))
                        .bg(rgb(PANEL))
                        .child(div().font_family(TITLE_FONT).text_lg().text_color(rgb(GOLD)).child("The parts of this view"))
                        .child(div().text_sm().text_color(rgb(MUTED)).child(
                            "Click a part to show or hide it. Right-click a part in the picture to hide it. Save keeps \
                             the change.",
                        ))
                        .child(list)
                        .child(
                            div()
                                .flex()
                                .gap_2()
                                .child(self.button("parts-all", "Show all", !self.hidden.is_empty(), cx, |t, cx| {
                                    t.hidden.clear();
                                    t.schedule_render(0, crate::PREVIEW_SIZE, cx);
                                    cx.notify();
                                }))
                                .child(div().flex_1())
                                .child(self.button("parts-close", "Close", true, cx, |t, cx| {
                                    t.parts_open = false;
                                    cx.notify();
                                })),
                        ),
                )
                .into_any_element(),
        )
    }

    fn messages(&self) -> Vec<AnyElement> {
        let mut out = Vec::new();
        for (text, colour) in [(&self.error, RED), (&self.notice, GREEN)] {
            if let Some(text) = text {
                out.push(div().text_sm().text_color(rgb(colour)).child(text.clone()).into_any_element());
            }
        }
        out
    }
}

fn page_state(page: &PageData) -> AnyElement {
    let (text, colour) = if !page.cast {
        ("The chapter has no cast for this aspect. Click Cast to make the page and the pictures.", AMBER)
    } else if page.current {
        ("The page of the last cast is current.", GREEN)
    } else {
        ("The chapter changed after the last cast. Click Cast to make the page and the pictures again.", AMBER)
    };
    div()
        .flex()
        .flex_col()
        .gap_1()
        .child(div().text_sm().text_color(rgb(colour)).child(text))
        .child(div().text_xs().text_color(rgb(MUTED)).child(short_folder(&page.folder)))
        .children(page.warnings.iter().map(|w| div().text_xs().text_color(rgb(AMBER)).child(format!("WARNING: {w}"))))
        .into_any_element()
}

/// The pages folder and the page folder, for example `pages/my-box--size-10`.
fn short_folder(folder: &str) -> String {
    let parts: Vec<&str> = folder.trim_end_matches('/').rsplit('/').take(2).collect();
    parts.into_iter().rev().collect::<Vec<_>>().join("/")
}

fn labelled(label: &'static str, field: AnyElement) -> impl IntoElement {
    div()
        .flex()
        .flex_col()
        .gap_0p5()
        .flex_1()
        .min_w_0()
        .child(div().text_xs().text_color(rgb(MUTED)).child(label))
        .child(div().flex().child(field))
}

fn number(value: Option<f64>) -> String {
    value.map(|v| format!("{v}")).unwrap_or_default()
}

fn dollars(value: Option<f64>) -> String {
    value.map_or_else(|| "—".to_string(), |v| format!("${v:.2}"))
}

/// A small Markdown view of the page text: headings, pictures, tables, lists, quotes, and paragraphs.
fn markdown(text: &str, folder: &Path) -> Vec<AnyElement> {
    let mut out = Vec::new();
    for line in text.lines() {
        let trimmed = line.trim();
        if trimmed.is_empty() {
            out.push(div().h(px(6.)).into_any_element());
        } else if let Some(h) = trimmed.strip_prefix("### ") {
            out.push(div().mt_2().font_family(TITLE_FONT).text_lg().child(h.to_string()).into_any_element());
        } else if let Some(h) = trimmed.strip_prefix("## ") {
            out.push(
                div()
                    .mt_3()
                    .pb_1()
                    .border_b_1()
                    .border_color(rgb(PARCHMENT_EDGE))
                    .font_family(TITLE_FONT)
                    .text_xl()
                    .child(h.to_string())
                    .into_any_element(),
            );
        } else if let Some(h) = trimmed.strip_prefix("# ") {
            out.push(div().font_family(TITLE_FONT).text_2xl().child(h.to_string()).into_any_element());
        } else if let Some((alt, path)) = image_line(trimmed) {
            out.push(
                div()
                    .flex()
                    .flex_col()
                    .items_center()
                    .child(
                        div()
                            .h(px(280.))
                            .w_full()
                            .flex()
                            .child(img(folder.join(path)).size_full().min_w_0().min_h_0().object_fit(ObjectFit::Contain)),
                    )
                    .child(div().text_xs().child(alt))
                    .into_any_element(),
            );
        } else if trimmed.starts_with('|') {
            if trimmed.chars().all(|c| matches!(c, '|' | '-' | ':' | ' ')) {
                continue;
            }
            let cells: Vec<String> =
                trimmed.trim_matches('|').split('|').map(|c| plain(c.trim())).collect();
            out.push(
                div()
                    .flex()
                    .gap_3()
                    .border_b_1()
                    .border_color(rgba(0x00000020))
                    .children(cells.into_iter().map(|c| div().flex_1().min_w_0().text_sm().child(c)))
                    .into_any_element(),
            );
        } else if let Some(rest) = trimmed.strip_prefix("- ") {
            out.push(div().pl_4().text_sm().child(format!("• {}", plain(rest))).into_any_element());
        } else if let Some(rest) = trimmed.strip_prefix("> ") {
            out.push(
                div()
                    .pl_3()
                    .border_l_2()
                    .border_color(rgb(AMBER))
                    .text_sm()
                    .child(plain(rest))
                    .into_any_element(),
            );
        } else {
            out.push(div().text_sm().child(plain(trimmed)).into_any_element());
        }
    }
    out
}

/// `![alt](path)` alone on a line.
fn image_line(line: &str) -> Option<(String, String)> {
    let rest = line.strip_prefix("![")?;
    let (alt, rest) = rest.split_once("](")?;
    let path = rest.strip_suffix(')')?;
    (!path.contains(' ')).then(|| (alt.to_string(), path.to_string()))
}

/// The text of a Markdown line with no links, no pictures, and no strong marks.
fn plain(text: &str) -> String {
    let mut out = String::new();
    let mut rest = text;
    while let Some(start) = rest.find('[') {
        let bang = start > 0 && rest[..start].ends_with('!');
        out.push_str(&rest[..if bang { start - 1 } else { start }]);
        let after = &rest[start + 1..];
        match after.split_once("](").and_then(|(label, tail)| tail.split_once(')').map(|(_, t)| (label, t))) {
            Some((label, tail)) => {
                out.push_str(if bang { "" } else { label });
                rest = tail;
            }
            None => {
                out.push('[');
                rest = after;
            }
        }
    }
    out.push_str(rest);
    out.replace("**", "").replace('`', "")
}
