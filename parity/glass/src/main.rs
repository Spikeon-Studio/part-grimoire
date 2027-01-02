//! Send each request of the glass to the oracle of the Blood version, with the code of the glass.
//! Use: `glass-check <a new copy of the demo chapter>`. The copy must have no pages. Put `bin` first in the PATH.
#![allow(dead_code)]

#[path = "../../../glass/src/camera.rs"]
mod camera;
#[path = "../../../glass/src/oracle.rs"]
mod oracle;

use std::collections::BTreeMap;
use std::path::Path;
use std::time::Instant;

use oracle::{IdMap, Oracle, Summons};
use serde_json::json;

fn main() -> Result<(), String> {
    let chapter = std::env::args().nth(1).ok_or("give the folder of a chapter")?;
    let summons = Summons { chapter, aspect: vec![], renderer: None };
    let start = Instant::now();
    let oracle = Oracle::summon(&summons)?;
    println!("summon: {:.2} s", start.elapsed().as_secs_f64());
    let first = oracle.views()?;
    let keys: Vec<&str> = first.views.iter().map(|v| v.key.as_str()).collect();
    assert_eq!(keys, ["sigil", "talisman:base", "talisman:cap", "rite:screws", "unveiling"]);
    assert!(!first.rules.is_empty() && first.aspects.len() == 1);

    let none = BTreeMap::new();
    for view in &first.views {
        let start = Instant::now();
        let picture = oracle.render(&view.key, view.camera, view.explode, &none, &[], 900)?;
        println!("render {}: {:.2} s", view.key, start.elapsed().as_secs_f64());
        assert!(Path::new(&picture.png).is_file() && picture.ids.is_some() == view.key.starts_with("rite:"));
        if let Some(path) = &picture.ids {
            let map = IdMap::read(path, picture.groups.clone())?;
            let found: std::collections::BTreeSet<&str> = (0..map.width * map.height)
                .filter_map(|i| map.group_at((i % map.width) as f64, (i / map.width) as f64))
                .map(|g| g.name.as_str())
                .collect();
            assert_eq!(found, ["M3x10 screw", "base", "cap"].into_iter().collect());
            assert!(picture.groups.iter().any(|g| g.moves && g.vector != [0.0, 0.0]));
        }
    }
    let factors = BTreeMap::from([("cap".to_string(), 0.5)]);
    let hide = vec!["base".to_string()];
    let saved = oracle.save("rite:screws", [-41.0, 36.0], Some(14.0), &factors, &hide)?;
    assert!(saved.view.camera == [-41.0, 36.0] && saved.view.explode == Some(14.0));
    assert!(saved.view.items.iter().any(|i| i.name == "cap" && i.factor == 0.5));
    assert!(saved.view.parts.iter().any(|p| p.name == "base" && p.hidden));
    assert!(!oracle.divine("rite:screws", [-40.0, 35.0], None, &none, &[])?.candidates.is_empty());

    let words = oracle.chapter()?;
    assert!(words.reagents.iter().any(|r| r.kind == "reagent") && words.total > 0.0);
    let words = oracle.edit(vec![json!({"path": ["chapter", "title"], "value": "A new title"})])?;
    assert_eq!(words.chapter["title"], "A new title");
    let refused = oracle.edit(vec![json!({"path": ["chapter", "version"], "value": 1.5})]);
    println!("a wrong change: {refused:?}");
    let added = oracle.add_rite(Some("rite:screws").map(|k| &k[5..]))?;
    assert!(added.chapter.views.iter().any(|v| v.key == added.key && v.free));
    assert!(oracle.remove_rite(&added.key)?.views.iter().all(|v| v.key != added.key));

    assert!(!oracle.page()?.cast);
    let mut lines = vec![];
    let start = Instant::now();
    oracle.cast(false, false, &mut |line| lines.push(line))?;
    println!("cast: {:.2} s, {} progress lines", start.elapsed().as_secs_f64(), lines.len());
    let page = oracle.page()?;
    assert!(page.cast && page.current && !page.pictures.is_empty() && lines.len() > 10);
    assert!(page.pictures.iter().all(|p| Path::new(&p.path).is_file()));
    assert!(oracle.aspect(&BTreeMap::new())?.aspect.is_empty());
    assert!(oracle.aspect(&BTreeMap::from([("size".to_string(), "3".to_string())])).is_err());
    assert_eq!(oracle.reload()?.title, "A new title");
    println!("ok: the glass can use each answer");
    Ok(())
}
