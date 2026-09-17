const QUESTIONS = [['colour', 'What is your favourite colour?'], ['mother', "What is your mother's name?"]];

export const RecoveryFields = ({ question, setQuestion, answer, setAnswer, lockQuestion = false, prefix = 'recovery' }) => <>
  <label className="auth-field" htmlFor={`${prefix}-question`}>
    <span>Choose your recovery question</span>
    <select id={`${prefix}-question`} data-testid={`${prefix}-question`} value={question} disabled={lockQuestion} onChange={e => setQuestion(e.target.value)} required>
      {QUESTIONS.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
    </select>
  </label>
  <label className="auth-field" htmlFor={`${prefix}-answer`}>
    <span>{QUESTIONS.find(([value]) => value === question)?.[1] || 'Your answer'}</span>
    <input id={`${prefix}-answer`} data-testid={`${prefix}-answer`} value={answer} onChange={e => setAnswer(e.target.value)} minLength={2} maxLength={150} required autoComplete="off" />
  </label>
</>;
