# frozen_string_literal: true

# Checks that a list query returns an item exactly when Item#readable? is true for the viewer.
#
# The including group must define +make_item(date:, target_event:)+, +make_event(board:)+ and
# +query_ids(viewer)+, and fix today's date between day 1 and day 20 of December 2015.
RSpec.shared_examples 'a query agreeing with Item#readable?' do
  # A guest, an outsider, a member, the author, an admin and the owner of +board+.
  #
  # @return [Array<User, nil>] one viewer per role
  def viewers_of(board, item)
    member = create(:board_membership, board: board, user: create(:user)).user
    [nil, create(:user), member, item.advent_calendar_item.user, create(:user, admin: true), board.owner]
  end

  %i[public protected private].each do |visibility|
    { published: 1, unpublished: 20 }.each do |state, date|
      it "matches Item#readable? for every role on a #{visibility} board when #{state}" do
        board = create(:board, :"#{visibility}_user")
        item = make_item(date: date, target_event: make_event(board: board))
        viewers = viewers_of(board, item)
        expect(viewers.map { |v| query_ids(v).include?(item.id) }).to eq(viewers.map { |v| item.readable?(v) })
      end
    end
  end
end
