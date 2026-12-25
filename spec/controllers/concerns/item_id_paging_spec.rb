# frozen_string_literal: true

require 'rails_helper'

RSpec.describe ItemIdPaging do
  let(:paginator) { Class.new { include ItemIdPaging }.new }
  let(:event) { create(:event, start_date: '2015-12-01', end_date: '2015-12-30') }

  def make_ids(count)
    Array.new(count) do |i|
      create(:item, advent_calendar_item: create(:advent_calendar_item, event: event, date: i + 1)).id
    end
  end

  def load_page(ids, page)
    paginator.send(:load_item_page, ids, page)
  end

  it 'cuts pages of 20 items' do
    expect(described_class::PAGE_SIZE).to eq(20)
  end

  it 'keeps the order of the ids', :aggregate_failures do
    ids = make_ids(3).reverse
    items, next_page = load_page(ids, 1)
    expect(items.map(&:id)).to eq(ids)
    expect(next_page).to be_nil
  end

  it 'returns 20 items and the next page number for 21 ids', :aggregate_failures do
    ids = make_ids(21)
    items, next_page = load_page(ids, 1)
    expect(items.map(&:id)).to eq(ids.first(20))
    expect(next_page).to eq(2)
  end

  it 'returns the rest on the last page', :aggregate_failures do
    ids = make_ids(21)
    items, next_page = load_page(ids, 2)
    expect(items.map(&:id)).to eq(ids.last(1))
    expect(next_page).to be_nil
  end

  it 'returns nothing past the last page' do
    expect(load_page(make_ids(2), 3)).to eq([[], nil])
  end

  it 'raises ArgumentError for a page that is not a positive integer', :aggregate_failures do
    [0, -1, nil, '1'].each do |page|
      expect { load_page([], page) }.to raise_error(ArgumentError)
    end
  end

  it 'raises KeyError for an id that no longer exists' do
    expect { load_page([Item.maximum(:id).to_i + 1], 1) }.to raise_error(KeyError)
  end
end
