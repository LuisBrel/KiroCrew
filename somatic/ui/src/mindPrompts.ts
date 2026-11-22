import { MoodState } from './types'

export interface PromptCategory {
  id: string
  label: string
  questions: string[]
}

export const PROMPT_BANK: PromptCategory[] = [
  {
    id: 'fight_with_gf',
    label: 'Relationship & Conflict',
    questions: [
      'What actually triggered the argument — the surface topic, or an unmet need underneath it?',
      'In this moment, what did you feel unheard or misunderstood about?',
      'If you set defensiveness aside for 30 seconds, what part of her perspective makes sense?',
      'What boundary or calm next step would protect both your peace and the relationship tonight?',
      'Are you looking to win the argument right now, or repair the connection?',
    ],
  },
  {
    id: 'low_self_esteem',
    label: 'Self-Worth & Inner Critic',
    questions: [
      'Whose voice does that self-criticism sound like, and would you ever talk that way to someone you care about?',
      'What single concrete action did you execute today despite not feeling 100%?',
      'Are you judging your entire worth from one bad moment, mistake, or mirror check?',
      'What is one objective piece of evidence from the past 7 days showing you are trying and moving forward?',
      'What does your body or mind actually need right now instead of harshness?',
    ],
  },
  {
    id: 'stressed_overwhelmed',
    label: 'Stress & Overwhelm',
    questions: [
      'Out of everything swirling in your head right now, what is the ONE thing that actually needs attention today?',
      'What are you carrying right now that isn’t even in your control today?',
      'How much of this tension is physical (under-slept, dehydrated, sedentary) vs. an actual crisis?',
      'What can you cleanly postpone to tomorrow without real consequence?',
    ],
  },
  {
    id: 'frustrated_angry',
    label: 'Frustration & Anger',
    questions: [
      'What expectation got violated just before the frustration spiked?',
      'If you wait 20 minutes and walk off the adrenaline, what would you wish you had said or done?',
      'Is this anger protecting a deeper feeling like hurt, embarrassment, or helplessness?',
      'What physical release (walk, cold water, heavy exhale) would discharge this before you act on it?',
    ],
  },
  {
    id: 'sad_depressed',
    label: 'Sadness, Hurt & Low Mood',
    questions: [
      'Where do you feel this heaviness in your body right now (chest, throat, stomach, behind eyes)?',
      'What loss, disappointment, or loneliness is asking to be acknowledged rather than numbed?',
      'What is the smallest, lowest-friction gentle thing you can do in the next 15 minutes (water, daylight, step outside)?',
      'Who is one safe person you could text honestly today without needing to perform?',
    ],
  },
  {
    id: 'tired_restless',
    label: 'Fatigue & Restlessness',
    questions: [
      'Are you genuinely physically exhausted, or mentally overstimulated from screens and decisions?',
      'What kept you from switching off properly last night or earlier today?',
      'What would a clean 30-minute recovery block without your phone look like tonight?',
    ],
  },
  {
    id: 'positive_growth',
    label: 'Momentum, Wins & Clarity',
    questions: [
      'What specific habit, conversation, or mindset made today feel solid?',
      'What did you say "no" to today that protected your energy or focus?',
      'How can you capture this momentum cleanly without burning out tomorrow?',
      'Who or what are you genuinely grateful for right now?',
    ],
  },
  {
    id: 'daily_decompression',
    label: 'Daily Check-In',
    questions: [
      'In three honest sentences, how did today actually feel from morning until now?',
      'What drained your battery most today, and what gave you energy back?',
      'What is one thing you want to leave behind today before you sleep?',
    ],
  },
]

export function getContextualPrompts(
  mood: MoodState,
  tags: string[],
): Array<{ category: string; question: string }> {
  const results: Array<{ category: string; question: string }> = []
  const addCat = (catId: string) => {
    const cat = PROMPT_BANK.find((c) => c.id === catId)
    if (!cat) return
    for (const q of cat.questions) {
      results.push({ category: cat.label, question: q })
    }
  }

  if (tags.includes('fight_with_gf') || tags.includes('relationship')) addCat('fight_with_gf')
  if (tags.includes('low_self_esteem') || tags.includes('body_image') || mood === 'low_self_esteem') {
    addCat('low_self_esteem')
  }
  if (mood === 'frustrated_angry') addCat('frustrated_angry')
  if (mood === 'stressed' || mood === 'overwhelmed') addCat('stressed_overwhelmed')
  if (mood === 'sad_hurt' || mood === 'horrible' || mood === 'depressed') addCat('sad_depressed')
  if (mood === 'tired_drained' || mood === 'restless') addCat('tired_restless')
  if (
    mood === 'focused_energized' ||
    mood === 'locked_in' ||
    mood === 'happy_grateful' ||
    mood === 'good' ||
    mood === 'motivated'
  ) {
    addCat('positive_growth')
  }

  addCat('daily_decompression')
  if (results.length < 6) addCat('stressed_overwhelmed')
  return results
}
