class_name JournalTips
extends BookPage
## The Tips part of the journal: every tip card the player has been shown, to be read again. Left their titles in groups, right the chosen one.

const PAD: float = QuestJournal.PAD
const TOP: float = 158.0
const ROW: float = 32.0

var tips: Tips
var chosen: TipDefinition


func setup(p_tips: Tips) -> void:
	tips = p_tips
	tips.changed.connect(refresh)


func refresh() -> void:
	if tips != null and is_visible_in_tree():
		queue_redraw()


func pick(t: TipDefinition) -> void:
	chosen = t
	queue_redraw()


func _paint() -> void:
	var all: Array[TipDefinition] = tips.told()
	if all.is_empty():
		para("What you learn on your way is written here.", Vector2(PAD, TOP + 20), QuestJournal.LEFT - 20, 18, UiStyle.TEXT_DIM)
		return
	if chosen == null or not all.has(chosen):
		chosen = all[-1]
	var y: float = TOP
	var part: String = ""
	for t: TipDefinition in all:
		if t.part != part:
			part = t.part
			y += 10.0 if y > TOP else 0.0
			say(part.to_upper(), Vector2(PAD, y + 14), 13, UiStyle.SELECTED_BORDER)
			y += 24.0
		var r: Rect2 = Rect2(PAD, y, QuestJournal.LEFT - 12, ROW - 3)
		var lit: bool = over(r)
		if t == chosen or lit:
			plate(r, Color(0.36, 0.28, 0.16, 0.9) if t == chosen else Color(0.28, 0.22, 0.16, 0.6), Color(UiStyle.SELECTED_BORDER, 0.4 if t == chosen else 0.15), 5)
		say(t.title, r.position + Vector2(14, 21), 18, UiStyle.TITLE if t == chosen else UiStyle.TEXT, true)
		spot(r, pick.bind(t))
		y += ROW
	var wide: float = 560.0
	var h: float = TipCard.height(chosen, wide)
	TipCard.card(self, chosen, Rect2(QuestJournal.RX + (QuestJournal.RW - wide) * 0.5, 230, wide, h))
