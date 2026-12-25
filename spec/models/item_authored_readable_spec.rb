# frozen_string_literal: true

require 'rails_helper'

RSpec.describe Item, '.authored_readable' do
  let(:author) { create(:user, name: 'writer') }
  let(:event) { create(:event, start_date: '2015-12-01', end_date: '2015-12-30') }

  before { allow(Time.zone).to receive(:today).and_return(Date.new(2015, 12, 10)) }

  # Creates an item on a new slot of +target_event+ owned by the author.
  #
  # @return [Item] the created item
  def make_item(date: 1, target_event: event, user: author, **slot_attrs)
    slot = create(:advent_calendar_item, event: target_event, date: date, user: user, **slot_attrs)
    create(:item, advent_calendar_item: slot)
  end

  def make_event(start_date: '2015-12-01', end_date: '2015-12-30', **attrs)
    create(:event, start_date: start_date, end_date: end_date, **attrs)
  end

  def authored(viewer = nil)
    described_class.authored_readable(author, viewer)
  end

  def count_queries(&)
    count = 0
    counter = ->(*, payload) { count += 1 unless %w[SCHEMA TRANSACTION].include?(payload[:name]) }
    ActiveSupport::Notifications.subscribed(counter, 'sql.active_record', &)
    count
  end

  it 'does not query per item' do
    3.times { |i| make_item(date: i + 1) }
    baseline = count_queries { authored }
    3.times { |i| make_item(date: i + 4) }
    expect(count_queries { authored }).to be <= baseline
  end

  it 'picks items by account, not by display name' do
    mine = make_item(user_name: 'same name')
    make_item(date: 2, user: create(:user), user_name: 'same name')
    expect(authored).to eq([mine.id])
  end

  it 'excludes unpublished items and slots without an item, even for the author and admins' do
    make_item(date: 20)
    create(:advent_calendar_item, event: event, date: 2, user: author)
    viewers = [nil, author, create(:user, admin: true)]
    expect(viewers.map { |viewer| authored(viewer) }).to all(be_empty)
  end

  it 'orders by year, month, day and id, all descending' do
    older_year = make_item(date: 30, target_event: make_event(start_date: '2014-12-01', end_date: '2014-12-30'))
    older_month = make_item(date: 30, target_event: make_event(start_date: '2015-11-01', end_date: '2015-11-30'))
    first = make_item(date: 5)
    same_day = make_item(date: 5, target_event: make_event)
    expect(authored).to eq([same_day.id, first.id, older_month.id, older_year.id])
  end

  it 'skips orphaned data whose event no longer exists' do
    gone = make_event
    make_item(target_event: gone)
    Event.where(id: gone.id).delete_all
    expect(authored).to be_empty
  end

  it 'skips orphaned data whose board no longer exists' do
    gone = create(:board, :public_user)
    make_item(target_event: make_event(board: gone))
    Board.where(id: gone.id).delete_all
    expect(authored).to be_empty
  end

  %i[public protected private].each do |visibility|
    context "with a #{visibility} board" do
      let(:member) { create(:user) }
      let(:board) { create(:board, :"#{visibility}_user") }
      let(:viewers) { [nil, create(:user), member, author, create(:user, admin: true), board.owner] }

      before { create(:board_membership, board: board, user: member) }

      it 'matches Item#readable? for every role' do
        item = make_item(target_event: make_event(board: board))
        expect(viewers.map { |v| authored(v).include?(item.id) }).to eq(viewers.map { |v| item.readable?(v) })
      end
    end
  end
end
