# frozen_string_literal: true

require 'rails_helper'

RSpec.describe 'items/_navigation' do
  let(:event) { create(:event) }
  let(:current_slot) { slot_with_item(2, 'current article') }
  let(:prev_slot) { slot_with_item(1, 'previous article') }
  let(:next_slot) { slot_with_item(3, 'next article') }
  # The event starts in November 2017, so every slot is published on this day.
  let(:today) { Date.new(2017, 11, 30) }

  def slot_with_item(date, title)
    slot = create(:advent_calendar_item, event: event, date: date)
    create(:item, advent_calendar_item: slot, title: title)
    slot.reload
  end

  def render_navigation(prev_item: nil, next_item: nil)
    render partial: 'items/navigation',
           locals: { date: current_slot.date, item: current_slot.item,
                     advent_calendar_item_prev: prev_item, advent_calendar_item_next: next_item }
  end

  def page
    Capybara.string(rendered)
  end

  def left
    page.find('.item-nav > .clearfix > .float-start')
  end

  def right
    page.find('.item-nav > .clearfix > .float-end')
  end

  def expect_link(container, slot)
    expect(container.text).to include(I18n.t('views.day_format', date: slot.date))
    expect(container).to have_css("a.alert-link[href='#{item_path(slot.item.id)}']", exact_text: slot.item.title)
  end

  def expect_empty(container)
    expect(container.text.strip).to eq ''
    expect(container).to have_no_css('a')
  end

  before do
    allow(Time.zone).to receive(:today).and_return(today)
  end

  shared_examples 'the navigation bar' do
    it 'shows the title line', :aggregate_failures do
      title = I18n.t('views.items._navigation.title', title: event.title, date: current_slot.date)
      expect(page.find('.item-nav > p')).to have_text(title)
    end

    it 'does not use the Bootstrap 3 float classes', :aggregate_failures do
      expect(page).to have_no_css('.pull-left')
      expect(page).to have_no_css('.pull-right')
    end
  end

  context 'with a previous and a published next article' do
    before { render_navigation(prev_item: prev_slot, next_item: next_slot) }

    it_behaves_like 'the navigation bar'

    it 'floats the previous link to the start and the next link to the end', :aggregate_failures do
      expect_link(left, prev_slot)
      expect_link(right, next_slot)
    end
  end

  context 'with only a previous article' do
    before { render_navigation(prev_item: prev_slot) }

    it_behaves_like 'the navigation bar'

    it 'shows the previous link and leaves the end side empty', :aggregate_failures do
      expect_link(left, prev_slot)
      expect_empty(right)
    end
  end

  context 'with a next article that is not published yet' do
    let(:today) { Date.new(2017, 11, 2) }

    before { render_navigation(prev_item: prev_slot, next_item: next_slot) }

    it_behaves_like 'the navigation bar'

    it 'hides the next link', :aggregate_failures do
      expect_link(left, prev_slot)
      expect_empty(right)
    end
  end

  context 'with only a next article' do
    before { render_navigation(next_item: next_slot) }

    it_behaves_like 'the navigation bar'

    it 'shows the next link and leaves the start side empty', :aggregate_failures do
      expect_empty(left)
      expect_link(right, next_slot)
    end
  end

  context 'without neighbouring articles (as in the preview)' do
    before { render_navigation }

    it_behaves_like 'the navigation bar'

    it 'leaves both sides empty', :aggregate_failures do
      expect_empty(left)
      expect_empty(right)
    end
  end
end
