# frozen_string_literal: true

require 'rails_helper'

RSpec.describe 'items/_like' do
  let(:item) { create(:item) }

  def like_by(name)
    create(:like, item: item, user: create(:user, name: name))
  end

  def trigger
    Capybara.string(rendered).find('a.like-count')
  end

  before do
    allow(view).to receive_messages(user_signed_in?: false, current_user: nil)
  end

  context 'when several users liked the item' do
    before do
      like_by('<b>T</b> & A')
      like_by('B')
      render partial: 'items/like', locals: { item: item }
    end

    it 'enables HTML mode and joins escaped names with <br/>', :aggregate_failures do
      expect(trigger['data-mdb-html']).to eq 'true'
      expect(trigger['data-mdb-content']).to eq '&lt;b&gt;T&lt;/b&gt; &amp; A<br/>B '
    end
  end

  context 'when one user liked the item' do
    before do
      like_by('Solo')
      render partial: 'items/like', locals: { item: item }
    end

    it 'shows the single name without a separator' do
      expect(trigger['data-mdb-content']).to eq 'Solo '
    end
  end

  context 'when nobody liked the item' do
    before { render partial: 'items/like', locals: { item: item } }

    it 'keeps the content unchanged (a single space)' do
      expect(trigger['data-mdb-content']).to eq ' '
    end
  end
end
