import { test, expect } from '@playwright/test'
import { accounts, closeOpenedContexts, openAs, openPage, rememberLogin } from './support/accounts.js'
import { futureEventPeriod, pastEventPeriod } from './support/dates.js'
import { createBoard, createEvent, joinDay, signUp, writeArticle } from './support/forms.js'
import { clearJsErrors, expectNoJsErrors, watchJsErrors } from './support/js-errors.js'

// Dedicated accounts: the other specs depend on what the shared accounts own (boards, slots), and
// boards.spec.js expects carol to own no board.
const writer = { name: 'apwriter', email: 'writer@authorpage.example.com', password: 'writer-password' }
const lurker = { name: 'aplurker', email: 'lurker@authorpage.example.com', password: 'lurker-password' }
// Another client address keeps these sign-ups out of the rate limit of setup.spec.js.
const signUpHeaders = { 'X-Forwarded-For': '203.0.113.8' }

const publicBoard = { boardId: 'e2e-author-pub', name: 'E2E 著者公開ボード', visibility: '公開' }
const privateBoard = { boardId: 'e2e-author-priv', name: 'E2E 著者非公開ボード', visibility: '非公開' }
const publicEvent = { name: 'e2e-author-pub-ev', title: 'E2E 著者公開イベント', ...pastEventPeriod() }
const privateEvent = { name: 'e2e-author-priv-ev', title: 'E2E 著者非公開イベント', ...pastEventPeriod() }
const futureEvent = { name: 'e2e-author-future-ev', title: 'E2E 著者未来イベント', ...futureEventPeriod() }
const eventPath = (board, event) => `/boards/${board.boardId}/events/${event.name}`

const title = (day) => `E2E 著者ページ記事 ${day}日`
const privateTitle = 'E2E 著者ページ非公開記事'
const futureTitle = 'E2E 著者ページ公開前記事'
// 21 public articles, so that the author page needs a second page.
const publicDays = 21
// Later than every public day, so that the private article is listed first for those who may see it.
const privateDay = 25

const entries = (page) => page.locator('ol.author-articles-list li.author-article')
const loadMore = (page) => page.getByRole('link', { name: 'もっと見る' })

const computed = (locator, property) =>
  locator.evaluate((el, name) => window.getComputedStyle(el).getPropertyValue(name), property)
const linkStyle = async (link) => ({
  color: await computed(link, 'color'),
  line: await computed(link, 'text-decoration-line'),
  opacity: await computed(link, 'opacity'),
})

// Set by the preparation test from the author link of an article header.
let authorPath

test.describe.serial('著者ページ', () => {
  test.beforeEach(async () => {
    clearJsErrors()
  })

  test.afterEach(async () => {
    await closeOpenedContexts()
    expectNoJsErrors()
  })

  test('準備: 公開ボード・非公開ボードに著者の記事を用意する', async ({ browser }) => {
    test.setTimeout(240000)
    for (const account of [writer, lurker]) {
      const { page } = await openPage(browser, { extraHTTPHeaders: signUpHeaders })
      await signUp(page, account)
      await rememberLogin(page, account)
    }
    const { page } = await openAs(browser, writer)
    await createBoard(page, publicBoard)
    await createEvent(page, publicEvent)
    for (let day = 1; day <= publicDays; day += 1) {
      await joinDay(page, eventPath(publicBoard, publicEvent), day)
      await writeArticle(page, title(day), '著者ページの本文')
    }
    await page.goto(`/boards/${publicBoard.boardId}`)
    await createEvent(page, futureEvent)
    await joinDay(page, eventPath(publicBoard, futureEvent), 1)
    await writeArticle(page, futureTitle, '公開前の本文')
    await createBoard(page, privateBoard)
    await createEvent(page, privateEvent)
    await joinDay(page, eventPath(privateBoard, privateEvent), privateDay)
    await writeArticle(page, privateTitle, '非公開の本文')
  })

  test('P-1 記事ヘッダーの著者名から著者ページに移ると、見出しと記事が新しい順に表示される', async ({ browser }) => {
    const { page } = await openPage(browser)
    watchJsErrors(page.context())
    await page.goto(`/search?q=${encodeURIComponent(title(publicDays))}`)
    await page.getByRole('link', { name: title(publicDays), exact: true }).click()
    await page.locator('.item-show-header-author').getByRole('link', { name: writer.name }).click()
    await expect(page).toHaveURL(/\/users\/\d+$/)
    authorPath = new URL(page.url()).pathname
    await expect(page.getByRole('heading', { level: 1, name: writer.name })).toBeVisible()
    await expect(entries(page).locator('.author-article-title')).toHaveText(
      Array.from({ length: 20 }, (_, index) => title(publicDays - index))
    )
    const first = entries(page).first()
    await expect(first.locator('.author-article-date')).toContainText(`${publicDays}日`)
    await expect(first.locator('.author-article-board')).toHaveText(publicBoard.name)
    await expect(first.locator('.author-article-event')).toHaveText(publicEvent.title)
  })

  test('P-2 著者ページのタイトルから記事を開ける', async ({ browser }) => {
    const { page } = await openPage(browser)
    await page.goto(authorPath)
    await entries(page).first().getByRole('link', { name: title(publicDays), exact: true }).click()
    await expect(page).toHaveURL(/\/items\/\d+$/)
    await expect(page.getByRole('heading', { name: title(publicDays) })).toBeVisible()
  })

  test('P-3 非公開ボードの記事と公開前の記事はゲスト・非メンバーに出ず、オーナーには非公開ボードの公開済み記事だけが追加で出る', async ({ browser }) => {
    const guest = await openPage(browser)
    const alice = await openAs(browser, accounts.alice)
    for (const { page } of [guest, alice]) {
      await page.goto(authorPath)
      await expect(entries(page).first()).toContainText(title(publicDays))
      await expect(page.getByText(privateTitle)).toHaveCount(0)
      await expect(page.getByText(futureTitle)).toHaveCount(0)
    }

    const owner = await openAs(browser, writer)
    await owner.page.goto(authorPath)
    await expect(entries(owner.page).first()).toContainText(privateTitle)
    await expect(entries(owner.page).nth(1)).toContainText(title(publicDays))
    await expect(owner.page.getByText(futureTitle)).toHaveCount(0)
  })

  test('P-4 見られる記事がないユーザーは空状態、存在しないユーザーは404になる', async ({ browser }) => {
    const admin = await openAs(browser, accounts.admin)
    await admin.page.goto('/users')
    await admin.page.locator('[data-controller=datatable] input[type=search]').fill(lurker.name)
    const row = admin.page.locator('#users tbody tr', { hasText: lurker.email })
    const lurkerId = (await row.locator('td').first().innerText()).trim()

    const { page } = await openPage(browser)
    await page.goto(`/users/${lurkerId}`)
    await expect(page.getByRole('heading', { level: 1, name: lurker.name })).toBeVisible()
    await expect(page.locator('.author-articles-empty')).toHaveText('公開されている記事はありません')
    await expect(entries(page)).toHaveCount(0)

    const response = await page.goto('/users/999999')
    expect(response.status()).toBe(404)
    await expect(page.getByText('404 Not Found')).toBeVisible()
  })

  test('P-5 21件以上は「もっと見る」で続きが同じ画面に追加され、最後にリンクが消える', async ({ browser }) => {
    const { page } = await openPage(browser)
    await page.goto(authorPath)
    await expect(entries(page)).toHaveCount(20)
    await loadMore(page).click()
    await expect(entries(page)).toHaveCount(publicDays)
    await expect(entries(page).last()).toContainText(title(1))
    await expect(loadMore(page)).toHaveCount(0)
    await expect(page).toHaveURL(new RegExp(`${authorPath}$`))
    // A link inside the appended frame must leave the frame and open the article.
    await entries(page).last().getByRole('link', { name: title(1), exact: true }).click()
    await expect(page).toHaveURL(/\/items\/\d+$/)
    await expect(page.getByRole('heading', { name: title(1) })).toBeVisible()
  })

  test('P-6 記事ヘッダーの著者名リンクは、ライト・ダークとも周囲と同じ色で下線がなく、ホバーで薄くなる', async ({ browser }) => {
    const { page } = await openPage(browser)
    watchJsErrors(page.context())
    await page.goto(authorPath)
    await entries(page).first().getByRole('link', { name: title(publicDays), exact: true }).click()
    await expect(page).toHaveURL(/\/items\/\d+$/)
    const link = page.locator('.item-show-header-author a.item-show-header-author-link')

    for (const theme of ['light', 'dark']) {
      await page.evaluate((value) => document.documentElement.setAttribute('data-theme', value), theme)
      // Compared with the surrounding text, never with a fixed color.
      const color = await computed(page.locator('.item-show-header-author'), 'color')
      expect(await computed(page.locator('.item-show-header-author small'), 'color')).toBe(color)
      const plain = { color, line: 'none', opacity: '1' }
      await expect.poll(() => linkStyle(link), theme).toEqual(plain)

      await link.hover()
      // Same color as the surrounding text, only faded.
      await expect.poll(async () => Number((await linkStyle(link)).opacity), theme).toBeLessThan(1)
      expect(await linkStyle(link), theme).toMatchObject({ color, line: 'none' })
      await page.mouse.move(0, 0)
      await expect.poll(() => linkStyle(link), theme).toEqual(plain)

      // Leave the link and come back with the keyboard, so that the browser shows keyboard focus.
      await link.focus()
      await page.keyboard.press('Shift+Tab')
      await page.keyboard.press('Tab')
      await expect(link, theme).toBeFocused()
      await expect.poll(() => linkStyle(link), theme).toEqual(plain)
      expect(await computed(link, 'outline-style'), theme).toBe('solid')
      await link.blur()
    }
  })
})
