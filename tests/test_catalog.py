"""Cross-record consistency for the fictional product catalog."""
from foodchain.app import SEED, all_records, lot


def test_catalog_references_and_label_values_are_consistent():
    brands = {b['id']: b for b in all_records('brands')}
    organizations = {o['id']: o for o in all_records('organizations')}
    products = {p['id']: p for p in all_records('products')}
    assert len(brands) == 2
    assert len(products) == 3
    for product in products.values():
        assert product['synthetic']
        assert brands[product['brand_id']]['name'] == product['brand_name']
        assert product['manufacturer_id'] in organizations
        nutrition = product['nutrition_per_100g']
        assert nutrition['carbohydrate_g'] == product['carbs_per_100g']
        assert nutrition['sugars_g'] <= nutrition['carbohydrate_g']
        assert nutrition['saturated_fat_g'] <= nutrition['fat_g']
        assert product['suitability_assessment'] == 'not_performed'
    for node in all_records('nodes'):
        if node['type'] == 'finished_lot':
            detail = lot(node['id'])
            assert node['product_id'] in products
            assert detail['lot_details']['manufacturer_lot_code'] == node['manufacturer_lot_code']
            assert detail['carbs_per_serving_g'] == round(detail['carbs_per_100g'] * detail['serving_g'] / 100, 1)
            assert node['production_date'] < node['best_before_date']
            assert detail['brand_name'] in node['label']


def test_evidence_describes_its_own_lot_and_issuer():
    organizations = {o['id'] for o in SEED['organizations']}
    evidence = {e['id']: e for e in SEED['evidence']}
    for node in SEED['nodes']:
        if node['type'] == 'finished_lot':
            for prefix in ['EV-', 'EV-SEVK-']:
                doc = evidence[prefix + node['id']]
                assert doc['synthetic'] and doc['issuer_id'] in organizations
                assert node['id'] in doc['body']
                assert node['manufacturer_lot_code'] in doc['body']
    assert next(p for p in SEED['products'] if p['id']=='BIS-003')['allergen_declaration_status'] == 'incomplete'
