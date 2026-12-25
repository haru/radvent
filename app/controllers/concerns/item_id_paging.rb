# frozen_string_literal: true

# Cuts one page out of an ordered list of item ids and loads its items.
#
# Shared by the screens that list articles with "load more" (see LoadMorePage).
module ItemIdPaging
  extend ActiveSupport::Concern

  # Number of items per page.
  PAGE_SIZE = 20

  private

  # Loads the items of one page, keeping the order of +ids+.
  #
  # The ids come from an earlier query, so an item deleted in between raises +KeyError+ (a 500,
  # deliberately not papered over; see ADR 0015).
  #
  # @param ids [Array<Integer>] the ordered item ids of all pages
  # @param page [Integer] the page number, starting at 1
  # @return [Array(Array<Item>, Integer), Array(Array<Item>, nil)] the items of the page, with slot, event and
  #   board loaded, and the next page number (nil on the last page)
  # @raise [ArgumentError] when page is not a positive Integer
  # @raise [KeyError] when an id of the page no longer exists
  def load_item_page(ids, page)
    require_positive_page!(page)
    offset = (page - 1) * PAGE_SIZE
    page_ids = offset < ids.size ? ids.slice(offset, PAGE_SIZE) : []
    by_id = Item.where(id: page_ids).includes(advent_calendar_item: { event: :board }).index_by(&:id)
    next_page = page + 1 if ids.size > offset + PAGE_SIZE
    [page_ids.map { |id| by_id.fetch(id) }, next_page]
  end

  # Rejects a page number that would silently slice from the end of the ids.
  #
  # @param page [Object] the page number to check
  # @return [void]
  # @raise [ArgumentError] when page is not a positive Integer
  def require_positive_page!(page)
    return if page.is_a?(Integer) && page.positive?

    raise ArgumentError, "page must be a positive Integer: #{page.inspect}"
  end
end
