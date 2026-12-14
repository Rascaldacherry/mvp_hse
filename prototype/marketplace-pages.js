"use strict";

// Never insert the saved document into the live page or send it to the server.
async function readMarketplacePage(file,shop){
 if(file.size>20*1024*1024)throw new Error('Файл больше 20 МБ.')
 const template=document.createElement('template')
 template.innerHTML=await file.text()
 const items=marketplaceCards(template.content,shop)
 if(!items.length)throw new Error('Карточки не найдены. Выберите HTML со списком товаров и ценами.')
 return items
}

// Also used in an isolated Chrome tab. Read only product metadata.
function marketplaceCards(root,shop){
 const items=[]
 if(shop==='ozon'){
  const seen=new Set()
  for(const a of root.querySelectorAll('a[href*="/product/"]')){
   const card=a.closest('.tile-root,[data-index],[data-widget="tileProduct"],[data-product-id]')
   const url=a.getAttribute('href').split(/[?#]/)[0]
   if(!card||seen.has(url))continue
   const img=card.querySelector('img')
   const label=card.querySelector('[data-widget="title"],[itemprop="name"],[class*="tsBody"],[class*="tsCompact"]')
   const title=(img?.getAttribute('alt')?.trim()||label?.textContent||a.getAttribute('title')||'').trim()
   const amounts=[...card.querySelectorAll('span')].filter(s=>!s.closest('del,s,strike')&&
    /^\s*[\d\s]+([.,]\d{1,2})?\s*₽\s*$/.test(s.textContent))
   const price=amounts[0]?.textContent.trim()
   if(!title||!price)continue
   const image_url=[img?.currentSrc,img?.getAttribute('data-src'),img?.getAttribute('src'),
    img?.getAttribute('srcset')?.split(' ')[0]].find(v=>/^(https:)?\/\/[^/]+\.(ozone\.ru|ozon\.ru|ozonusercontent\.com)\//i.test(v))
   const cardPrice=/с\s+ozon\s+картой/i.test(card.textContent)
   items.push({url,title,price,image_url,cardPrice})
   seen.add(url)
   if(items.length===100)break
  }
  return items
 }
 for(const card of root.querySelectorAll('[data-marker="item"]')){
  const link=card.querySelector('a[data-marker="item-title"],a[itemprop="url"]')
  const url=link?.getAttribute('href')?.split(/[?#]/)[0]
  const title=(link?.textContent.trim()||link?.getAttribute('title')||'').replace(/\s+/g,' ')
  const amount=card.querySelector('meta[itemprop="price"]')?.content||
   card.querySelector('[data-marker="item-price"]')?.textContent||''
  const currency=card.querySelector('meta[itemprop="priceCurrency"]')?.content
  const price=Number(amount.replace(/\s+/g,'').replace(/₽$/,''))
  if(!url||!title||!Number.isSafeInteger(price)||price<=0||(currency&&currency!=='RUB'))continue
  const img=card.querySelector('img[itemprop="image"],[data-marker="item-photo"] img,img')
  const image_url=[card.querySelector('meta[itemprop="image"]')?.content,
   img?.getAttribute('data-src'),img?.getAttribute('src'),img?.getAttribute('srcset')?.split(' ')[0]]
   .find(value=>/^(https:)?\/\/[^/]+\.avito\.(st|ru)\//i.test(value))
  const city=card.querySelector('[itemprop="addressLocality"]')?.getAttribute('content')
  items.push({url,title,price,city,image_url})
  if(items.length===100)break
 }
 return items
}
