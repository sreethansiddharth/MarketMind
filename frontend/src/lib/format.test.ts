import { ageLabel, formatChange, formatDateIST, formatINR } from './format'

describe('formatters', () => {
  it('formats rupees with Indian grouping and the ₹ unit', () => {
    expect(formatINR(500000, 0)).toBe('₹5,00,000')
  })

  it('never relies on colour alone: arrow, sign and word', () => {
    expect(formatChange(1.256)).toEqual({ text: '+1.26%', arrow: '▲', word: 'up' })
    expect(formatChange(-0.4)).toEqual({ text: '−0.40%', arrow: '▼', word: 'down' })
    expect(formatChange(0).word).toBe('unchanged')
    expect(formatChange(null).text).toBe('n/a')
  })

  it('shows timestamps in IST', () => {
    expect(formatDateIST('2025-10-15T10:00:00Z')).toContain('3:30')
    expect(formatDateIST('2025-10-15T10:00:00Z')).toContain('IST')
    expect(formatDateIST('2025-06-30')).toContain('2025')
  })

  it('describes age', () => {
    const now = new Date('2025-10-15T12:00:00Z')
    expect(ageLabel('2025-10-15T11:30:00Z', now)).toBe('30 min ago')
    expect(ageLabel('2025-10-13T13:00:00Z', now)).toBe('47 h ago')
    expect(ageLabel('2025-10-13T12:00:00Z', now)).toBe('2 days ago')
  })
})
