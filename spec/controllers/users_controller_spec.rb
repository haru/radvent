# frozen_string_literal: true

require 'rails_helper'

RSpec.describe UsersController do
  let(:user) { create(:user, admin: true) }

  before { sign_in user }

  describe 'GET index' do
    it 'returns http success' do
      get :index
      expect(response).to have_http_status(:success)
    end
  end

  describe 'GET #edit_info' do
    it 'assigns @menu as :users' do
      get :edit_info, params: { id: user }
      expect(assigns(:menu)).to eq :users
    end

    it 'renders the :edit_info template' do
      get :edit_info, params: { id: user }
      expect(response).to render_template :edit_info
    end
  end

  describe 'GET #edit_info authorization' do
    render_views

    let(:target_user) { create(:user, email: 'target@example.com', name: 'targetuser') }
    let(:requested_id) { target_user.id }

    before { target_user }

    shared_examples 'a forbidden page without user info' do
      before { get :edit_info, params: { id: requested_id } }

      it 'responds with 403 without exposing the email address or name', :aggregate_failures do
        expect(response).to have_http_status(:forbidden)
        expect(response.body).not_to include('target@example.com', 'targetuser')
      end
    end

    context 'when not signed in' do
      before { sign_out user }

      it_behaves_like 'a forbidden page without user info'
    end

    context 'when a non-admin user opens another user' do
      before { sign_in create(:user) }

      it_behaves_like 'a forbidden page without user info'
    end

    context 'when a non-admin user opens own account' do
      let(:non_admin) { create(:user) }
      let(:requested_id) { non_admin.id }

      before { sign_in non_admin }

      it_behaves_like 'a forbidden page without user info'
    end

    context 'when a non-admin user opens a non-existent id' do
      let(:requested_id) { User.maximum(:id).to_i + 1 }

      before { sign_in create(:user) }

      it_behaves_like 'a forbidden page without user info'
    end

    context 'when signed in as admin' do
      before { get :edit_info, params: { id: target_user.id } }

      it 'responds with success showing the email address and name', :aggregate_failures do
        expect(response).to have_http_status(:success)
        expect(response.body).to include('target@example.com', 'targetuser')
      end
    end
  end

  describe 'PUT #update_info' do
    let(:other_user) { create(:user, admin: false) }

    context 'with valid params' do
      before do
        put :update_info, params: { id: other_user, user: { email: 'aaa@bbb.com', name: 'newname', admin: true } }
      end

      it 'assigns @user as requested user' do
        expect(assigns(:user).id).to eq other_user.id
      end

      it 'updates email and name', :aggregate_failures do
        other_user.reload
        expect(other_user.email).to eq 'aaa@bbb.com'
        expect(other_user.name).to eq 'newname'
      end

      it 'grants admin status' do
        expect(other_user.reload.admin).to be true
      end

      it 'redirects to edit_user_path with 303 See Other', :aggregate_failures do
        expect(response).to redirect_to edit_user_path(id: other_user)
        expect(response).to have_http_status(:see_other)
      end

      it 'sets the update success notice' do
        expect(flash[:notice]).to eq I18n.t('users.updated')
      end
    end

    context 'when the update fails' do
      render_views

      before { put :update_info, params: { id: other_user, user: { email: 'not-an-email' } } }

      it 'renders the :edit_info template' do
        expect(response).to render_template :edit_info
      end

      it 'does not set a success notice' do
        expect(flash[:notice]).to be_nil
      end

      it 'answers 422 so Turbo accepts the page', :aggregate_failures do
        expect(response).to have_http_status(:unprocessable_content)
        expect(other_user.reload.email).not_to eq 'not-an-email'
      end

      it 'renders it in the admin layout with the error message', :aggregate_failures do
        expect(response).to render_template(layout: 'admin')
        expect(assigns(:menu)).to eq :users
        page = Capybara.string(response.body)
        expect(page).to have_css('.invalid-feedback, .alert-danger')
      end
    end
  end

  describe 'delete #destroy' do
    it 'delete requested user' do
      other_user = create(:user, admin: false)
      delete :destroy, params: { id: other_user }
      expect(User.find_by(id: other_user.id)).to be_nil
    end

    it 'redirect to users_path' do
      other_user = create(:user, admin: false)
      delete :destroy, params: { id: other_user }
      expect(response).to redirect_to users_path
    end
  end

  describe 'GET #show' do
    render_views

    let(:author) { create(:user, name: 'writer') }
    let(:event) { create(:event, title: 'Winter Calendar', start_date: '2015-12-01', end_date: '2015-12-30') }
    let(:page) { Capybara.string(response.body) }

    before { allow(Time.zone).to receive(:today).and_return(Date.new(2015, 12, 31)) }

    # Creates an item on a new slot of +target_event+ owned by the author.
    #
    # @return [Item] the created item
    def make_item(title: 'title', date: 1, target_event: event)
      slot = create(:advent_calendar_item, event: target_event, date: date, user: author)
      create(:item, advent_calendar_item: slot, title: title)
    end

    it 'shows the account name as the heading', :aggregate_failures do
      get :show, params: { id: author.id }
      expect(response).to have_http_status(:success)
      expect(page).to have_css('h1.author-page-name', exact_text: 'writer')
    end

    context 'with an article on a user board' do
      let(:board_event) do
        create(:event, title: 'Board Calendar', board: create(:board, :public_user, name: 'My Board'),
                       start_date: '2015-12-01', end_date: '2015-12-30')
      end
      let(:item) { make_item(title: 'Hello', date: 5, target_event: board_event) }
      let(:entry) { page.find('ol.author-articles-list li.author-article') }

      before do
        item
        get :show, params: { id: author.id }
      end

      it 'links the title and shows the publish date', :aggregate_failures do
        date = I18n.t('users.show.post_date', year: 2015, month: 12, day: 5)
        expect(entry).to have_link('Hello', href: item_path(item))
        expect(entry).to have_css('.author-article-date', exact_text: date)
      end

      it 'shows the board and the event', :aggregate_failures do
        expect(entry).to have_css('.author-article-board', exact_text: 'My Board')
        expect(entry).to have_css('.author-article-event', exact_text: 'Board Calendar')
      end
    end

    it 'labels the TOP board like the other screens' do
      make_item
      get :show, params: { id: author.id }
      expect(page).to have_css('.author-article-board', exact_text: controller.helpers.system_title)
    end

    it 'orders the articles newest first' do
      older = make_item(date: 1)
      newer = make_item(date: 2)
      get :show, params: { id: author.id }
      expect(page.all('.author-article a').pluck(:href)).to eq([item_path(newer), item_path(older)])
    end

    it 'shows at most 20 articles' do
      21.times { |i| make_item(date: i + 1) }
      get :show, params: { id: author.id }
      expect(page).to have_css('li.author-article', count: 20)
    end

    # Creates an article on an event and a user board of its own, so nothing is shared between rows.
    def make_item_on_own_board
      board_event = create(:event, board: create(:board, :public_user), start_date: '2015-12-01',
                                   end_date: '2015-12-30')
      make_item(target_event: board_event)
    end

    # Renders the author page as a guest and returns how many queries it took.
    #
    # @return [Integer] the number of queries, without schema and transaction statements
    def count_show_queries
      sign_out user
      count = 0
      counter = ->(*, payload) { count += 1 unless %w[SCHEMA TRANSACTION].include?(payload[:name]) }
      ActiveSupport::Notifications.subscribed(counter, 'sql.active_record') { get :show, params: { id: author.id } }
      count
    end

    it 'does not query per article while rendering', :aggregate_failures do
      3.times { make_item_on_own_board }
      baseline = count_show_queries
      3.times { make_item_on_own_board }
      expect(count_show_queries).to be <= baseline
      expect(page).to have_css('li.author-article', count: 6)
    end

    it 'is routed without taking over the devise paths', :aggregate_failures do
      routes = Rails.application.routes
      expect(routes.recognize_path('/users/1')).to include(controller: 'users', action: 'show', id: '1')
      expect(routes.recognize_path('/users/sign_in')).to include(controller: 'users/sessions', action: 'new')
      expect(routes.recognize_path('/users/edit')).to include(controller: 'users/registrations', action: 'edit')
    end

    context 'when the viewer can read none of the articles' do
      before { sign_out user }

      # Renders the author page of +account+.
      #
      # @return [Capybara::Node::Simple] the parsed body
      def author_page_of(account)
        get :show, params: { id: account.id }
        Capybara.string(response.body)
      end

      # Lists the elements inside the author page section.
      #
      # @return [Array<String>] tag and class of every element
      def structure_of(body)
        body.find('section.author-page').all('*').map { |node| "#{node.tag_name}.#{node[:class]}" }
      end

      # Creates a user whose only article is on a private board.
      #
      # @return [User] the user
      def author_on_private_board
        hidden_event = create(:event, board: create(:board, :private_user), start_date: '2015-12-01',
                                      end_date: '2015-12-30')
        slot = create(:advent_calendar_item, event: hidden_event, user: create(:user))
        create(:item, advent_calendar_item: slot, title: 'Secret')
        slot.user
      end

      it 'shows the account name and the empty message instead of a list', :aggregate_failures do
        body = author_page_of(author)
        expect(response).to have_http_status(:success)
        expect(body).to have_css('h1.author-page-name', exact_text: 'writer')
        expect(body).to have_css('p.author-articles-empty', exact_text: I18n.t('users.show.empty'))
        expect(body).to have_no_css('ol.author-articles-list')
      end

      it 'renders the same page for no articles, unpublished only and hidden board only', :aggregate_failures do
        without_articles = structure_of(author_page_of(create(:user)))
        make_item(target_event: create(:event, start_date: '2016-12-01', end_date: '2016-12-30'))
        others = [author, author_on_private_board].map { |account| structure_of(author_page_of(account)) }
        expect(others).to all(eq(without_articles))
        expect(response.body).not_to include('Secret')
      end
    end

    it 'answers 404 for a user that does not exist', :aggregate_failures do
      get :show, params: { id: User.maximum(:id).to_i + 1 }
      expect(response).to have_http_status(:not_found)
      expect(response).to render_template('errors/notfound')
    end

    context 'with a private board' do
      let(:board) { create(:board, :private_user) }
      let(:member) { create(:user) }
      let(:private_event) do
        create(:event, board: board, start_date: '2015-12-01', end_date: '2015-12-30')
      end

      before do
        create(:board_membership, board: board, user: member)
        make_item(title: 'Open article', date: 1)
        make_item(title: 'Secret article', date: 2, target_event: private_event)
        sign_out user
      end

      # Returns the titles listed for the viewer.
      #
      # @return [Array<String>] titles in display order
      def titles_for(viewer)
        sign_in viewer if viewer
        get :show, params: { id: author.id }
        page.all('.author-article a').map(&:text)
      end

      it 'hides it from a guest without asking to sign in', :aggregate_failures do
        expect(titles_for(nil)).to eq(['Open article'])
        expect(response).to have_http_status(:success)
        expect(response.body).not_to include('Secret article')
      end

      it 'hides it from a non-member and the non-member author', :aggregate_failures do
        expect(titles_for(create(:user))).to eq(['Open article'])
        expect(titles_for(author)).to eq(['Open article'])
      end

      it 'shows it to a member, the owner and an admin' do
        lists = [member, board.owner, user].map { |viewer| titles_for(viewer) }
        expect(lists).to all(eq(['Secret article', 'Open article']))
      end
    end
  end

  describe 'GET #show and #page load more' do
    render_views

    let(:author) { create(:user, name: 'writer') }
    let(:page) { Capybara.string(response.body) }
    let(:events) { create_list(:event, 2, start_date: '2015-12-01', end_date: '2015-12-30') }

    before { allow(Time.zone).to receive(:today).and_return(Date.new(2015, 12, 31)) }

    # Creates +count+ articles of the author. Two events share every date, so publish dates are tied.
    #
    # @return [Array<Item>] the items in creation order
    def make_items(count)
      Array.new(count) do |i|
        slot = create(:advent_calendar_item, event: events[i % 2], date: (i / 2) + 1, user: author)
        create(:item, advent_calendar_item: slot)
      end
    end

    # Returns the article links of the rendered body.
    #
    # @return [Array<String>] hrefs in display order
    def article_links
      Capybara.string(response.body).all('.author-article a').pluck(:href)
    end

    # Returns the expected links for +items+: newest date first, then newest id.
    #
    # @return [Array<String>] hrefs
    def newest_first(items)
      sorted = items.sort_by { |item| [item.advent_calendar_item.date, item.id] }
      sorted.reverse.map { |item| item_path(item) }
    end

    it 'makes the titles leave the load-more frame' do
      make_items(21)
      get :page, params: { id: author.id, page: '2' }
      expect(page).to have_css(".author-article-title a[data-turbo-frame='_top']", count: 1)
    end

    it 'offers the next page when there are more than 20 articles', :aggregate_failures do
      make_items(21)
      get :show, params: { id: author.id }
      expect(page).to have_css("turbo-frame#author-articles-page-2 a[href='/users/#{author.id}/page?page=2']")
    end

    it 'offers no next page for 20 articles' do
      make_items(20)
      get :show, params: { id: author.id }
      expect(page).to have_no_css('turbo-frame')
    end

    it 'returns the following articles as a frame without the layout', :aggregate_failures do
      items = make_items(21)
      get :page, params: { id: author.id, page: '2' }
      expect(response).to render_template(layout: false)
      expect(page).to have_css('turbo-frame#author-articles-page-2 li.author-article', count: 1)
      expect(article_links).to eq(newest_first(items).drop(20))
    end

    it 'offers no further page after the last one' do
      make_items(21)
      get :page, params: { id: author.id, page: '2' }
      expect(page).to have_no_css('turbo-frame#author-articles-page-3')
    end

    # Requests the first page and pages 2 and 3.
    #
    # @return [Array<String>] the article links of the three pages
    def links_of_three_pages
      get :show, params: { id: author.id }
      [2, 3].reduce(article_links) do |links, number|
        get :page, params: { id: author.id, page: number.to_s }
        links + article_links
      end
    end

    it 'keeps the order across pages without gaps or duplicates' do
      items = make_items(41)
      expect(links_of_three_pages).to eq(newest_first(items))
    end

    it 'nests the frame of the following page' do
      make_items(41)
      get :page, params: { id: author.id, page: '2' }
      expect(page).to have_css("turbo-frame#author-articles-page-3 a[href='/users/#{author.id}/page?page=3']")
    end

    it 'returns an empty frame past the last page', :aggregate_failures do
      make_items(1)
      get :page, params: { id: author.id, page: '2' }
      expect(response).to have_http_status(:success)
      expect(page).to have_css('turbo-frame#author-articles-page-2')
      expect(page).to have_no_css('li.author-article')
    end

    [nil, 'abc', '1'].each do |number|
      it "answers 422 for page=#{number.inspect}" do
        get :page, params: { id: author.id, page: number }.compact
        expect(response).to have_http_status(:unprocessable_content)
      end
    end

    it 'answers 404 for a missing user before checking the page number' do
      get :page, params: { id: User.maximum(:id).to_i + 1, page: 'abc' }
      expect(response).to have_http_status(:not_found)
    end

    # Creates an article of the author on a private board.
    #
    # @return [Item] the item
    def make_hidden_item
      private_event = create(:event, board: create(:board, :private_user), start_date: '2015-12-01',
                                     end_date: '2015-12-30')
      create(:item, advent_calendar_item: create(:advent_calendar_item, event: private_event, user: author))
    end

    it 'applies the same readability to guests as the first page', :aggregate_failures do
      items = make_items(21)
      make_hidden_item && sign_out(user)
      get :page, params: { id: author.id, page: '2' }
      expect(response).to have_http_status(:success)
      expect(article_links).to eq(newest_first(items).drop(20))
    end
  end

  describe 'admin actions on a user that does not exist' do
    render_views

    let(:missing_id) { User.maximum(:id).to_i + 1 }

    shared_examples 'a not found page' do
      it 'answers 404 without changing any user', :aggregate_failures do
        user
        expect { perform }.not_to(change { User.order(:id).pluck(:id, :name, :email, :admin) })
        expect(response).to have_http_status(:not_found)
        expect(response).to render_template('errors/notfound')
      end
    end

    context 'with GET edit_info' do
      def perform
        get :edit_info, params: { id: missing_id }
      end

      it_behaves_like 'a not found page'
    end

    context 'with PUT update_info' do
      def perform
        put :update_info, params: { id: missing_id, user: { name: 'changed' } }
      end

      it_behaves_like 'a not found page'
    end

    context 'with DELETE destroy' do
      def perform
        delete :destroy, params: { id: missing_id }
      end

      it_behaves_like 'a not found page'
    end
  end
end
