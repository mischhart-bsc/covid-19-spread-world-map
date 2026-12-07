"""Operations on the Natural Earth country outlines: main landmass and land neighbours."""
import numpy as np
import pandas as pd
import shapely

# Areas drawn separately by Natural Earth that the WHO data counts as part of a country.
PART_OF = {"SOL": "SOM", "CYN": "CYP"}  # Somaliland, Northern Cyprus (Natural Earth ADM0_A3 codes)


def main_landmass(geometry, gap=7.0):
    """The largest part of a country together with every part reachable from it in steps of at most `gap` degrees.
    Keeps island states together but leaves out remote territories (French Guiana, Bouvet Island, Hawaii, ...)."""
    parts = np.array(getattr(geometry, "geoms", [geometry]), dtype=object)
    centres = shapely.centroid(parts)
    area = shapely.area(parts) * np.cos(np.radians(shapely.get_y(centres)))  # square degrees shrink towards the poles
    tree = shapely.STRtree(parts)
    keep = {int(np.argmax(area))}
    todo = list(keep)
    while todo:
        for j in tree.query(parts[todo.pop()], predicate="dwithin", distance=gap).tolist():
            if j not in keep:
                keep.add(j)
                todo.append(j)
    return shapely.union_all(parts[sorted(keep)])


def land_borders(world, countries):
    """Pairs (a, b) of ISO-3 codes whose outlines touch, restricted to `countries`.

    `world` is the unsimplified Natural Earth table, in which neighbours share their border points. Only the main
    landmass counts, so that e.g. French Guiana (reported separately by WHO) does not make France Brazil's neighbour.
    """
    iso3 = world["ISO_A3_EH"].where(world["ISO_A2_EH"] != "XK", "XKX")
    iso3 = iso3.where(~world["ADM0_A3"].isin(PART_OF), world["ADM0_A3"].map(PART_OF))
    table = world[["geometry"]].assign(iso3=iso3)
    table = table[table["iso3"].isin(countries)].dissolve(by="iso3")
    shapes = np.array([main_landmass(g) for g in table.geometry], dtype=object)
    first, second = shapely.STRtree(shapes).query(shapes, predicate="intersects")
    codes = table.index.to_numpy()
    pairs = sorted((codes[i], codes[j]) for i, j in zip(first, second) if codes[i] < codes[j])
    return pd.DataFrame(pairs, columns=["a", "b"])
