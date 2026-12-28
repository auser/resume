#let profile = if "profile" in sys.inputs {
  json(bytes(sys.inputs.profile))
} else {
  json("application-profile.json")
}

#set document(title: profile.name + " - Application Resume", author: profile.name)
#let ink = rgb("#26313b")
#let navy = rgb("#223b49")
#let muted = rgb("#485b65")
#set page(paper: "us-letter", margin: (x: 0.65in, y: 0.59in))
#set text(font: ("Arial", "Liberation Sans", "Libertinus Serif"), size: 11pt, fill: ink, lang: "en", hyphenate: false)
#set par(leading: 0.7em, spacing: 0.78em)
// Keep literal hyphens away from line endings where PDF extractors may drop them.
#show regex("[\p{L}\d]+(-[\p{L}\d]+)+"): box
#set heading(numbering: none)
#show heading.where(level: 1): set text(size: 25pt, fill: navy)
#show heading.where(level: 2): set text(size: 10pt, fill: navy, tracking: 0.07em)
#show heading.where(level: 2): set block(above: 1em, below: 0.52em)
#show heading.where(level: 3): set text(size: 11pt, fill: navy)
#show heading.where(level: 3): set block(above: 0.95em, below: 0.58em)

= #profile.name
#text(fill: muted, weight: "semibold")[#profile.target.title | #profile.target.focus]

#text(size: 9.5pt, fill: muted)[
  #profile.contact_lines.map(text).join(linebreak())
]

#line(length: 100%, stroke: 0.55pt + navy)

== SUMMARY
#profile.summary

== SKILLS
#for skill in profile.skills [
  *#(skill.label):* #skill.text

]

== EXPERIENCE
#let jobs = profile.experience.filter(job => job.highlights.any(b => b.include))
#for earlier in (false, true) {
  let group = jobs.filter(job => job.earlier == earlier)
  if earlier and group.len() > 0 [== EARLIER EXPERIENCE]
  for job in group {
    block(breakable: false)[
      === #job.company #text(weight: "regular", fill: ink)[| #job.title] #h(0.8em)#text(size: 9.5pt, weight: "regular", fill: muted)[#job.period]
      #list(
        marker: [•],
        tight: true,
        spacing: 0.78em,
        ..job.highlights.filter(b => b.include).map(b => {
          show regex("\$\d[\d,.]*[KMB]\+?|\d[\d,.]*[KMB]?[%+]|18 security claims|no guest network device|per-run capability grants"): strong
          text(b.text)
        }),
      )
    ]
  }
}

== EDUCATION
*#profile.education.institution* | #profile.education.period

#profile.education.degrees.join("; ")
